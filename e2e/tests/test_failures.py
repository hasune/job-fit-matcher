"""장애 내성: 한 소스·한 채널·Claude 호출이 실패해도 나머지는 정상 발송되고 실패가 표시되는가."""
from __future__ import annotations

import pytest

import scenario as S
from conftest import last_run_stats, mails, make_home, records, reset, run_jobfit, secret_hits


def _run(tmp_path, country, lang="ko", faults=None, env=None, args=("run",)):
    reset(faults)
    home = make_home(tmp_path, country, lang)
    p = run_jobfit(home, *args, env=env)
    return home, p, mails()


def test_ats_board_failure_is_reported_and_rest_sent(tmp_path):
    home, p, ms = _run(tmp_path, "us", "en", faults={"greenhouse:acmeco": 500})
    assert p.returncode == 0, p.stderr[-1500:]
    assert len(ms) == 1
    txt = ms[0]["Text"]
    assert "Platform Engineering Manager" in txt          # lever (다른 소스) 는 정상
    assert "acmeco" in txt.lower() or "AcmeCo" in txt, "board failure not shown in briefing footer"


def test_saramin_bad_key_is_reported(tmp_path):
    home, p, ms = _run(tmp_path, "kr", "ko", env={"SARAMIN_API_KEY": "wrong-key-0000"})
    assert p.returncode == 0, p.stderr[-1500:]
    txt = ms[0]["Text"]
    assert "MLOps 플랫폼 아키텍트" in txt                    # 원티드는 정상
    assert "사람인" in txt and "access-key" in txt


def test_wanted_hang_does_not_drop_other_wanted_jobs(tmp_path):
    home, p, ms = _run(tmp_path, "kr", "ko", faults={"path:/wanted/wd/1009": "hang"})
    assert p.returncode == 0, p.stderr[-1500:]
    txt = ms[0]["Text"]
    assert "AI 플랫폼 엔지니어" in txt, "jobs after the hanging id were lost"  # 1007
    assert "플랫폼 엔지니어 (75점)" in txt                                  # 1012 (hang 이후 id)


@pytest.mark.parametrize("mode", ["broken_json", "truncated", "is_error", "exit1", "timeout", "empty"])
def test_score_failures_are_contained(tmp_path, mode):
    home, p, ms = _run(tmp_path, "au", "en", env={"FAKE_CLAUDE_FAULTS": f"score={mode}"})
    assert p.returncode == 0, p.stderr[-1500:]
    assert "Traceback" not in p.stderr
    assert len(ms) == 1, "briefing must still be sent (with failures listed)"
    txt = ms[0]["Text"]
    fails = [ln for ln in txt.splitlines() if ln.lower().startswith("failed")]
    assert fails, "scoring failures not shown"
    assert all(len(f) < 220 for f in fails), f"raw model output dumped into briefing: {fails[0][:300]}"
    assert not any("{" in f or "structured_output" in f for f in fails), fails[0][:300]
    assert not secret_hits(p.stdout, p.stderr, txt)


def test_no_struct_output_falls_back_to_result_text(tmp_path):
    home, p, ms = _run(tmp_path, "au", "en", env={"FAKE_CLAUDE_FAULTS": "score=no_struct"})
    assert p.returncode == 0
    assert "Head of ML Platform" in ms[0]["Text"]


def test_discover_failure_keeps_ats_watch(tmp_path):
    home, p, ms = _run(tmp_path, "us", "en", env={"FAKE_CLAUDE_FAULTS": "discover=exit1"})
    assert p.returncode == 0, p.stderr[-1500:]
    txt = ms[0]["Text"]
    assert "Staff ML Platform Engineer" in txt
    assert "websearch-us" in txt, "web-search failure not shown"


def test_one_channel_down_others_delivered(tmp_path):
    home, p, ms = _run(tmp_path, "jp", "ja", faults={"slack": 500})
    assert p.returncode == 0, p.stderr[-1500:]
    assert len(ms) == 1
    assert records("discord") and records("telegram")
    st = last_run_stats(home)
    assert any(f.startswith("slack") for f in st["failures"]), st["failures"]
    assert not secret_hits(p.stdout, p.stderr, str(st))


def test_all_channels_down_exits_cleanly_and_retries_next_time(tmp_path):
    home, p, ms = _run(tmp_path, "ca", "en", faults={"slack": 500, "discord": 500, "telegram": 500},
                       env={"SMTP_HOST": "mailpit-down.invalid"})
    assert p.returncode != 0
    assert "Traceback" not in p.stderr, p.stderr[-800:]
    assert not secret_hits(p.stdout, p.stderr)
    # 아무 데도 못 보냈으니 다음 실행에서 다시 보내야 한다
    reset()
    p2 = run_jobfit(home, "run", "--force")
    assert p2.returncode == 0, p2.stderr[-800:]
    assert len(mails()) == 1 and "ML Platform Lead" in mails()[0]["Text"]


def test_telegram_wrong_token_does_not_leak_token(tmp_path):
    home, p, ms = _run(tmp_path, "kr", "en", env={"TELEGRAM_BOT_TOKEN": "999:e2e-telegram-secret-Rt7-wrong"})
    st = last_run_stats(home)
    assert any(f.startswith("telegram") for f in st["failures"])
    assert "e2e-telegram-secret" not in p.stdout + p.stderr + str(st) + ms[0]["Text"]
