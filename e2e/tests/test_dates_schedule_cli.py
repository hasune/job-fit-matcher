"""날짜 경계·타임존, 스케줄 등록 명령, 프로필·doctor CLI."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from datetime import date, timedelta

import pytest

import scenario as S
from conftest import env_for, make_home, run_jobfit


@pytest.mark.parametrize("tz", ["Asia/Seoul", "UTC", "America/Los_Angeles", "Pacific/Auckland"])
def test_saramin_deadline_is_kst_date_in_any_timezone(tmp_path, tz):
    """사람인 마감 타임스탬프는 한국 날짜 기준. 사용자/CI 타임존과 무관하게 같은 날짜여야 한다."""
    ts = S.kst_midnight_ts(5)
    code = ("from jobfit.adapters.saramin import parse_job;"
            f"print(parse_job({{'id':'1','active':1,'expiration-timestamp':'{ts}','close-type':{{'code':'1'}},"
            "'position':{'title':'x'}}).due)")
    out = subprocess.run([sys.executable, "-c", code], env={**os.environ, "TZ": tz}, capture_output=True, text=True)
    from datetime import datetime
    exp = datetime.fromtimestamp(ts, S.KST).date().isoformat()
    assert out.stdout.strip() == exp, f"TZ={tz}: {out.stdout.strip()} != {exp} {out.stderr[-300:]}"


def test_dday_boundaries():
    from jobfit.notify.digest import build_digest, dday
    from jobfit.adapters.base import Job
    t = date.today()
    assert dday(t.isoformat(), "ko") == "D-DAY" and dday(t.isoformat(), "en") == "Due today" and dday(t.isoformat(), "ja") == "本日締切"
    assert dday((t + timedelta(days=3)).isoformat()) == "D-3"
    assert dday("2026-12-01T23:59:59+09:00") in ("D-DAY",) or dday("2026-12-01T23:59:59+09:00").startswith(("D-", "마감"))
    sc = {"score": 90, "reasons": ["r"], "concern": "c"}
    for n, sec in ((0, "sec_urgent"), (3, "sec_urgent"), (4, "sec_picks")):
        j = Job("company", f"x{n}", "C", f"P{n}", "https://c.example/1", due=(t + timedelta(days=n)).isoformat())
        d = build_digest([{"job": j, "score": sc}], [], {}, lang="en")
        from jobfit.notify.i18n import t as tr
        titles = [s[0] for s in d["sections"] if s[2]]
        assert titles == [tr("en", sec)], (n, titles)


@pytest.mark.parametrize("due", ["2026.12.31", "12/31", "상시", "ASAP", "2026-02-30", "", None])
def test_odd_deadline_strings_never_crash(due):
    from jobfit.adapters.base import Job
    from jobfit.notify.digest import build_digest
    from jobfit.notify.email import html_of
    j = Job("company", "odd", "C", "P", "https://c.example/1", due=due)
    d = build_digest([{"job": j, "score": {"score": 90, "reasons": ["r"], "concern": "c"}}], [], {}, lang="en")
    html_of(d)


def test_schedule_install_prints_valid_cron_lines(tmp_path):
    home = make_home(tmp_path / "with space", "kr", "en")
    p = run_jobfit(home, "schedule", "install", "--time", "08:00", "--time", "18:30", "--time", "08:00")
    assert p.returncode == 0, p.stderr[-800:]
    lines = [ln for ln in p.stdout.splitlines() if re.match(r"^\d+ \d+ \* \* \* ", ln)]
    assert [ln.split()[:2] for ln in lines] == [["0", "8"], ["30", "18"]], p.stdout
    for ln in lines:
        assert "/uv' run jobfit run" in ln or "/uv run jobfit run" in ln, "uv must be an absolute path"
        assert "'" + str(home) in ln or str(home).replace(" ", "\\ ") in ln, "home path with space must be quoted"
        assert "data/logs" in ln
    # 로그 경로에 공백이 있으면 리다이렉트가 깨진다
    for ln in lines:
        redirect = ln.split(">>", 1)[1].strip()
        assert redirect.startswith("'") or " " not in redirect.split(" 2>&1")[0], f"unquoted log path: {redirect}"
    assert not re.search(r"[가-힣]", p.stdout), "UI language is en but schedule output is Korean"


def test_schedule_rejects_bad_time_cleanly(tmp_path):
    home = make_home(tmp_path, "kr", "en")
    p = run_jobfit(home, "schedule", "install", "--time", "25:00")
    assert p.returncode != 0 and "Traceback" not in p.stderr, p.stderr[-600:]


def test_profile_and_doctor(tmp_path):
    home = make_home(tmp_path, "kr", "ja")
    (home / "profile.yaml").unlink()
    (home / "inputs" / "resume.md").write_text("# 가상 인물\n- ML 플랫폼 리드 10년\n", "utf-8")
    p = run_jobfit(home, "profile")
    assert p.returncode == 0, p.stderr[-800:]
    assert "core_skills" in (home / "profile.yaml").read_text("utf-8")
    d = run_jobfit(home, "doctor")
    assert "Traceback" not in d.stderr, d.stderr[-800:]
    assert "✔ profile.yaml" in d.stdout


def test_run_without_profile_explains(tmp_path):
    home = make_home(tmp_path, "us", "en")
    (home / "profile.yaml").unlink()
    p = run_jobfit(home, "run")
    assert p.returncode != 0 and "Traceback" not in p.stderr
    assert "profile" in (p.stdout + p.stderr).lower()
