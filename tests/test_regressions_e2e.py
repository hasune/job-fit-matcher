"""E2E(e2e/BUGS.md)에서 찾은 버그의 빠른 회귀 테스트 — 모든 OS CI 에서 돈다. 데이터는 가상."""
import json
import os
import subprocess
import sys
import time
from datetime import date, timedelta

import pytest

from jobfit.adapters.base import AdapterError, Job, normalize_date


def _d(n):
    return (date.today() + timedelta(days=n)).isoformat()


def test_b01_wanted_broken_page_is_adapter_error_and_others_continue(monkeypatch):
    from jobfit.adapters import wanted
    with pytest.raises(AdapterError):
        wanted.parse_detail("1", "<html>no next data</html>")
    with pytest.raises(AdapterError):
        wanted.parse_detail("1", '<script id="__NEXT_DATA__">{broken</script>')
    good = ('<script id="__NEXT_DATA__" type="application/json">'
            + json.dumps({"props": {"pageProps": {"initialData": {"position": "P", "company": {"company_name": "C"}}}}})
            + "</script>")
    pages = {"1": "<html>renewed</html>", "2": TimeoutError("timed out"), "3": good}

    def fake_get(url, **kw):
        p = pages[url.rsplit("/", 1)[1]]
        if isinstance(p, Exception):
            raise p
        return p
    monkeypatch.setattr(wanted, "get", fake_get)
    ad = wanted.WantedAdapter(["1", "2", "3"], delay=(0, 0), log=lambda *a: None)
    jobs = ad.fetch(10)
    assert [j.job_id for j in jobs] == ["3"] and len(ad.problems) == 2


def test_b03_dedupe_same_id_and_cross_site():
    from jobfit.pipeline import dedupe
    sc = lambda n: {"score": n}  # noqa: E731
    w = Job("wanted", "9", "(주)다중상사", "데이터 플랫폼 엔지니어", "u1")
    s = Job("saramin", "8", "다중상사", "데이터  플랫폼 엔지니어", "u2")
    c = Job("company", "x", "Acme, Inc.", "ML Lead", "u3")
    hits = [{"job": s, "score": sc(82)}, {"job": w, "score": sc(82)}, {"job": c, "score": sc(90)},
            {"job": c, "score": sc(90)}]
    kept, merged = dedupe(hits)
    assert sorted(h["job"].site for h in kept) == ["company", "wanted"]
    assert ("saramin", "8") in merged


def test_b04_past_deadline_is_rejected():
    from jobfit.filters import reject_reason
    assert reject_reason(Job("wanted", "1", "C", "P", "u", due=_d(-1)), {})
    assert reject_reason(Job("wanted", "1", "C", "P", "u", due=_d(0)), {}) is None


@pytest.mark.parametrize("raw,iso", [("2026.12.31 (금) 23:59", "2026-12-31"), ("2026/1/5", "2026-01-05"),
                                     ("2026年12月3日", "2026-12-03"), ("2026-12-01T23:59:59+09:00", "2026-12-01"),
                                     ("상시", None), ("ASAP", None), ("2026-02-30", None), ("", None)])
def test_b08_deadline_formats(raw, iso):
    assert normalize_date(raw) == iso
    assert Job("c", "1", "C", "P", "u", due=raw or None).due == iso


@pytest.mark.skipif(sys.platform == "win32", reason="time.tzset 없음")
@pytest.mark.parametrize("tz", ["UTC", "America/Los_Angeles"])
def test_b07_saramin_deadline_kst(tz):
    from datetime import datetime, time as dtime, timezone
    kst = timezone(timedelta(hours=9))
    ts = int(datetime.combine(date(2026, 12, 15), dtime(0, 0), kst).timestamp())
    code = ("from jobfit.adapters.saramin import _date;" f"print(_date({ts}))")
    out = subprocess.run([sys.executable, "-c", code], env={**os.environ, "TZ": tz}, capture_output=True, text=True)
    assert out.stdout.strip() == "2026-12-15", out.stderr


def test_b05_claude_errors_do_not_carry_raw_output(monkeypatch):
    from jobfit import claude

    class P:
        returncode, stderr = 0, ""
        stdout = '{"type":"result","structured_output": {,, "secret-ish": "model text ' + "x" * 500
    monkeypatch.setattr(claude.subprocess, "run", lambda *a, **k: P())
    with pytest.raises(claude.ClaudeError) as e:
        claude.ask_json("p", {})
    assert "{" not in str(e.value) and len(str(e.value)) < 120

    class Q(P):
        returncode, stderr, stdout = 1, "boom\n" + "Error: something failed " + "y" * 400, ""
    monkeypatch.setattr(claude.subprocess, "run", lambda *a, **k: Q())
    with pytest.raises(claude.ClaudeError) as e:
        claude.ask_json("p", {})
    assert len(str(e.value)) < 200


def test_b09_lead_apply_label_names_the_platform():
    from jobfit.notify.digest import apply_text
    j = Job("lead", "1", "C", "P", "https://www.jobkorea.co.kr/Recruit/GI_Read/1", apply_type="platform")
    assert "잡코리아" in apply_text(j, {"apply_channel": "platform"}, "ko")[0]
    assert "jobkorea.co.kr" in apply_text(j, {"apply_channel": "platform"}, "en")[0]


def test_b11_cron_quotes_paths_and_bad_time_is_clean(tmp_path, monkeypatch):
    from jobfit import schedule
    from jobfit.messages import set_ui_lang
    set_ui_lang("en")
    try:
        monkeypatch.setattr(schedule.platform, "system", lambda: "Linux")
        root = tmp_path / "with space"
        out = schedule.install(root, schedule.parse_times(["8:00"]))
        line = out.splitlines()[1]
        import shlex
        log = shlex.quote(str(root / "data" / "logs" / "daily.log"))  # OS 구분자 그대로 (Windows 에선 \\)
        assert line.startswith("0 8 * * * ") and f">> {log} 2>&1" in line and log.startswith("'")
        assert "crontab -e" in out.splitlines()[0] and not any("가" <= ch <= "힣" for ch in out)
        with pytest.raises(ValueError, match="Invalid time"):
            schedule.parse_times(["25:00"])
        with pytest.raises(ValueError, match="Invalid time"):
            schedule.parse_times(["8am"])
    finally:
        set_ui_lang(None)


def test_b12_mail_has_date_and_message_id(monkeypatch):
    from jobfit.config import Settings
    from jobfit.notify import email as em
    sent = {}

    class FakeSMTP:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, **k): pass
        def login(self, *a): pass
        def send_message(self, msg): sent["msg"] = msg
    monkeypatch.setattr(em.smtplib, "SMTP", FakeSMTP)
    em.send(Settings(smtp_host="h", smtp_user="u@example.test", smtp_password="p", notify_email="to@example.test"),
            "제목", "본문", "<p>본문</p>")
    msg = sent["msg"]
    assert msg["Date"] and msg["Message-ID"].endswith("@example.test>")


def test_design_uses_neutral_palette_and_one_accent():
    """디자인 원칙: 무채색 + 포인트 색 하나(마감 임박·회사 사이트 불일치 경고에만)."""
    import re as _re
    from jobfit.notify import digest_html as D
    from jobfit.notify.digest import build_digest
    from jobfit.notify.email import html_of
    from jobfit.notify.sample import sample_global
    hits, failures, stats, reminders, dropped = sample_global("us", "en")
    html = html_of(build_digest(hits, failures, stats, reminders=reminders, dropped=dropped, lang="en"))
    colors = {c.lower() for c in _re.findall(r"#[0-9a-fA-F]{6}\b", html)}
    assert colors <= {D.INK, D.SUB, D.MUTED, D.LINE, D.PAPER, D.ACCENT}, colors
    assert "background:#" not in html.replace(f"background:{D.INK}", "").replace(f"background:{D.PAPER}", "")
    calm = Job("company", "z", "C", "P", "https://c.example/1", due=_d(20))
    html2 = html_of(build_digest([{"job": calm, "score": {"score": 80, "reasons": ["r"], "concern": "c"}}], [], {}, lang="en"))
    assert D.ACCENT not in html2, "accent color must only mark urgent deadlines / mismatches"
