"""E2E 공용 도구: 가상 사용자 홈 만들기, jobfit 실행, Mailpit·목 서버 기록 읽기, 언어 섞임·비밀값 검사."""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest
import yaml

import scenario as S

MOCK = os.environ.get("E2E_MOCK", "http://mock:8080")
MAILPIT = os.environ.get("E2E_MAILPIT", "http://mailpit:8025")
ART = Path(os.environ.get("E2E_ARTIFACTS", "/tmp/e2e-artifacts"))
FAKE = str(Path(__file__).resolve().parents[1] / "fake_claude" / "claude")

HANGUL = re.compile(r"[ᄀ-ᇿ㄰-㆏가-힯]")
KANA = re.compile(r"[぀-ヿㇰ-ㇿｦ-ﾟ]")
FORBIDDEN = {"ko": (KANA,), "en": (HANGUL, KANA), "ja": (HANGUL,)}


def http(method: str, url: str, body: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode("utf-8", "replace")
        return json.loads(raw) if raw and raw[0] in "[{" else raw


def reset(faults: dict | None = None):
    http("POST", f"{MOCK}/_reset", {})
    if faults:
        http("POST", f"{MOCK}/_faults", faults)
    http("DELETE", f"{MAILPIT}/api/v1/messages")


def records(channel: str | None = None) -> list[dict]:
    rs = http("GET", f"{MOCK}/_records")
    return [r for r in rs if channel is None or r.get("channel") == channel]


def mails() -> list[dict]:
    lst = http("GET", f"{MAILPIT}/api/v1/messages?limit=500")["messages"]
    return [http("GET", f"{MAILPIT}/api/v1/message/{m['ID']}") for m in lst]


def mail_raw(mid: str) -> str:
    return http("GET", f"{MAILPIT}/api/v1/message/{mid}/raw")


def env_for(home: Path, extra: dict | None = None) -> dict:
    env = {
        "PATH": os.environ["PATH"], "HOME": str(home), "TZ": os.environ.get("TZ", "Asia/Seoul"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""), "LANG": "C.UTF-8",
        "JOBFIT_HOME": str(home), "CLAUDE_BIN": FAKE, "FAKE_CLAUDE_LOG": str(home / "claude.jsonl"),
        "E2E_MOCK": MOCK,
        "JOBFIT_WANTED_BASE": f"{MOCK}/wanted", "JOBFIT_SARAMIN_BASE": f"{MOCK}/saramin/job-search",
        "JOBFIT_GREENHOUSE_BASE": f"{MOCK}/greenhouse", "JOBFIT_LEVER_BASE": f"{MOCK}/lever",
        "JOBFIT_ASHBY_BASE": f"{MOCK}/ashby", "JOBFIT_TELEGRAM_BASE": f"{MOCK}/telegram",
        "JOBFIT_CLAUDE_TIMEOUT": "5", "DELAY_MIN_SEC": "0", "DELAY_MAX_SEC": "0",
        "FIT_THRESHOLD": str(S.THRESHOLD), "MAX_DETAILS": "30", "MAX_VERIFY": "20",
        "SMTP_HOST": "mailpit", "SMTP_PORT": "1025", "SMTP_USER": "e2e-user", "NOTIFY_EMAIL": "persona@example.test",
        "SMTP_FROM": "job-fit <jobfit@example.test>", "TELEGRAM_CHAT_ID": S.TELEGRAM_CHAT_ID,
        "SSL_CERT_FILE": os.environ.get("SSL_CERT_FILE", ""), **S.SECRETS,
    }
    env.update(extra or {})
    return {k: v for k, v in env.items() if v is not None}


def make_home(tmp: Path, country: str, lang: str, *, channels=("email", "slack", "discord", "telegram"),
              prefs_extra: dict | None = None) -> Path:
    home = tmp / f"home-{country}-{lang}"
    (home / "inputs").mkdir(parents=True, exist_ok=True)
    prefs = S.prefs_for(country, lang, channels)
    prefs.update(prefs_extra or {})
    (home / "preferences.yaml").write_text(yaml.safe_dump(prefs, allow_unicode=True), "utf-8")
    (home / "profile.yaml").write_text(yaml.safe_dump(S.PROFILE, allow_unicode=True), "utf-8")
    ids = [S.public_url(j) for j in S.JOBS if j["kind"] == "wanted"]
    (home / "inputs" / "wanted_urls.txt").write_text("# 가상 공고\n" + "\n".join(ids) + "\n", "utf-8")
    return home


def run_jobfit(home: Path, *args: str, env: dict | None = None, timeout: int = 240):
    return subprocess.run([sys.executable, "-m", "jobfit.cli", *args], cwd=home, env=env_for(home, env),
                          capture_output=True, text=True, timeout=timeout)


def claude_calls(home: Path) -> list[dict]:
    p = home / "claude.jsonl"
    return [json.loads(x) for x in p.read_text("utf-8").splitlines()] if p.exists() else []


def last_run_stats(home: Path) -> dict:
    db = sqlite3.connect(home / "data" / "jobfit.db")
    r = db.execute("SELECT status, stats_json FROM runs ORDER BY id DESC LIMIT 1").fetchone()
    return {"status": r[0], **json.loads(r[1] or "{}")}


def verbatim_strings(country: str) -> list[str]:
    """원문 표기 그대로 나와도 되는 문자열(회사명·직무명·플랫폼 원문 근무지) — 언어 검사에서 뺀다."""
    out = set()
    for j in S.jobs_for(country):
        out |= {j["company"], j["position"].replace("​", "").strip()}
        if j.get("location"):
            out.add(j["location"])
    out |= {"서울 > 강남구", "서울 강남구", "서울"}
    return sorted(out, key=len, reverse=True)


def leaks(text: str, lang: str, country: str) -> list[str]:
    import html as h
    t = h.unescape(text)
    for v in verbatim_strings(country):
        t = t.replace(v, " ")
        for k in range(4, len(v)):  # 요약 표에서 말줄임된 원문 이름 ("매우긴이름…")
            t = t.replace(v[:k] + "…", " ")
    found = []
    for p in FORBIDDEN[lang]:
        for m in p.finditer(t):
            found.append(t[max(0, m.start() - 25): m.end() + 25].replace("\n", " "))
    return found[:5]


def secret_hits(*blobs: str) -> list[str]:
    return [s for s in S.SECRET_VALUES for b in blobs if s in (b or "")]


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def shoot(browser, html: str, name: str) -> dict:
    """데스크톱(1200)·모바일(390) 폭 스크린샷 + 가로 넘침 측정."""
    ART.mkdir(parents=True, exist_ok=True)
    out = {}
    for label, w in (("desktop", 1200), ("mobile", 390)):
        page = browser.new_page(viewport={"width": w, "height": 900}, device_scale_factor=1)
        page.set_content(html, wait_until="load")
        out[label] = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: window.innerWidth,"
                                   " wide: [...document.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right"
                                   " > window.innerWidth + 1).slice(0, 5).map(e => e.tagName + ':' + (e.textContent||'').trim().slice(0, 40))})")
        page.screenshot(path=str(ART / f"{name}-{label}.png"), full_page=True)
        page.close()
    return out
