"""로컬 SQLite 기록: 본 공고(원문 스냅샷 포함)·점수·발송 여부·실행 이력."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  site TEXT, job_id TEXT, company TEXT, position TEXT, due TEXT, url TEXT,
  raw_json TEXT, first_seen TEXT, last_seen TEXT,
  PRIMARY KEY (site, job_id));
CREATE TABLE IF NOT EXISTS scores (
  site TEXT, job_id TEXT, score INTEGER, breakdown_json TEXT, reasons_json TEXT,
  concern TEXT, scored_at TEXT, PRIMARY KEY (site, job_id));
CREATE TABLE IF NOT EXISTS sent (
  site TEXT, job_id TEXT, sent_at TEXT, PRIMARY KEY (site, job_id));
CREATE TABLE IF NOT EXISTS verifications (
  site TEXT, job_id TEXT, result_json TEXT, checked_at TEXT, PRIMARY KEY (site, job_id));
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT, status TEXT, stats_json TEXT);
"""


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def runs_today(self) -> int:
        today = datetime.now().date().isoformat()
        return self.db.execute(
            "SELECT COUNT(*) FROM runs WHERE started_at >= ? AND status NOT IN ('dry-run')", (today,)).fetchone()[0]

    def briefed_today(self) -> bool:
        """오늘 이미 정식 브리핑(실제 발송)을 보냈는가 → 이후 실행은 새 추천만 보내는 간결 모드."""
        today = datetime.now().date().isoformat()
        return self.db.execute("SELECT 1 FROM runs WHERE started_at >= ? AND status = 'ok'",
                               (today,)).fetchone() is not None

    def start_run(self, status="running") -> int:
        cur = self.db.execute("INSERT INTO runs(started_at,status) VALUES(?,?)", (now(), status))
        self.db.commit()
        return cur.lastrowid

    def finish_run(self, run_id: int, status: str, stats: dict):
        self.db.execute("UPDATE runs SET status=?, stats_json=? WHERE id=?",
                        (status, json.dumps(stats, ensure_ascii=False), run_id))
        self.db.commit()

    def known(self, site: str, job_id: str) -> bool:
        return self.db.execute("SELECT 1 FROM jobs WHERE site=? AND job_id=?", (site, job_id)).fetchone() is not None

    def upsert_job(self, job):
        t = now()
        self.db.execute(
            """INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?)
               ON CONFLICT(site,job_id) DO UPDATE SET last_seen=excluded.last_seen,
               due=excluded.due, raw_json=excluded.raw_json""",
            (job.site, job.job_id, job.company, job.position, job.due, job.url,
             json.dumps(job.to_dict(), ensure_ascii=False), t, t))
        self.db.commit()

    def get_score(self, site, job_id):
        r = self.db.execute("SELECT score, breakdown_json, reasons_json, concern FROM scores WHERE site=? AND job_id=?",
                            (site, job_id)).fetchone()
        if not r:
            return None
        return {"score": r[0], "breakdown": json.loads(r[1]), "reasons": json.loads(r[2]), "concern": r[3]}

    def save_score(self, site, job_id, s: dict):
        self.db.execute("INSERT OR REPLACE INTO scores VALUES(?,?,?,?,?,?,?)",
                        (site, job_id, s["score"], json.dumps(s.get("breakdown", {}), ensure_ascii=False),
                         json.dumps(s.get("reasons", []), ensure_ascii=False), s.get("concern", ""), now()))
        self.db.commit()

    def is_closed(self, site, job_id) -> bool:
        """이미 마감으로 확인된 공고(플랫폼 상태 또는 회사 사이트 확인)."""
        r = self.db.execute("SELECT json_extract(raw_json,'$.status') FROM jobs WHERE site=? AND job_id=?",
                            (site, job_id)).fetchone()
        if r and r[0] == "close":
            return True
        v = self.db.execute("SELECT json_extract(result_json,'$.status') FROM verifications WHERE site=? AND job_id=?",
                            (site, job_id)).fetchone()
        return bool(v and v[0] == "closed")

    def skip(self, site, job_id) -> bool:
        return self.was_sent(site, job_id) or self.is_closed(site, job_id)

    def was_sent(self, site, job_id) -> bool:
        return self.db.execute("SELECT 1 FROM sent WHERE site=? AND job_id=?", (site, job_id)).fetchone() is not None

    def mark_sent(self, items):
        t = now()
        self.db.executemany("INSERT OR IGNORE INTO sent VALUES(?,?,?)", [(s, j, t) for s, j in items])
        self.db.commit()

    # --- 지원처 확인 캐시 ---
    def get_verification(self, site, job_id, max_age_hours: int = 20):
        r = self.db.execute("SELECT result_json, checked_at FROM verifications WHERE site=? AND job_id=?",
                            (site, job_id)).fetchone()
        if not r or datetime.fromisoformat(r[1]) < datetime.now() - timedelta(hours=max_age_hours):
            return None
        return json.loads(r[0])

    def save_verification(self, site, job_id, v: dict):
        self.db.execute("INSERT OR REPLACE INTO verifications VALUES(?,?,?,?)",
                        (site, job_id, json.dumps(v, ensure_ascii=False), now()))
        self.db.commit()

    # --- 이전에 평가했지만 아직 보내지 않은 고득점 공고 (검색 결과는 매번 달라지므로 DB 에서 이어받음) ---
    def pending_hits(self, threshold: int, max_age_days: int = 14):
        since = (datetime.now() - timedelta(days=max_age_days)).isoformat(timespec="seconds")
        today = datetime.now().date().isoformat()
        rows = self.db.execute(
            """SELECT j.raw_json, s.score, s.breakdown_json, s.reasons_json, s.concern
               FROM scores s JOIN jobs j ON j.site=s.site AND j.job_id=s.job_id
               LEFT JOIN sent t ON t.site=s.site AND t.job_id=s.job_id
               WHERE t.job_id IS NULL AND s.score >= ? AND j.first_seen >= ?
                 AND (j.due IS NULL OR substr(j.due,1,10) >= ?)""",
            (threshold, since, today)).fetchall()
        return [(json.loads(r[0]), {"score": r[1], "breakdown": json.loads(r[2]), "reasons": json.loads(r[3]),
                                    "concern": r[4]}) for r in rows]

    # --- 리마인더: 이전에 보낸 공고 중 마감이 다가온 것 ---
    def sent_due_within(self, days: int):
        today = datetime.now().date()
        rows = self.db.execute(
            """SELECT j.raw_json FROM sent s JOIN jobs j ON j.site=s.site AND j.job_id=s.job_id
               WHERE j.due IS NOT NULL AND substr(j.due,1,10) BETWEEN ? AND ?""",
            (today.isoformat(), (today + timedelta(days=days)).isoformat())).fetchall()
        return [json.loads(r[0]) for r in rows]
