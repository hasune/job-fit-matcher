"""사용자에게 보이는 문구는 독자 언어의 평범한 말로 (docs/WORDING.md). 데이터는 가상."""
import re

import pytest

from jobfit.messages import M, set_ui_lang
from jobfit.notify.digest import build_digest, foot_text
from jobfit.notify.email import html_of
from jobfit.notify.i18n import T
from jobfit.notify.sample import sample_digest, sample_global

# 개발자 용어 — 브리핑·CLI 문구에 나오면 안 된다
JARGON = re.compile(r"임계|しきい|閾値|threshold|필터|フィルタ|filtered|스코어링|スコアリング|verified|파싱|구조화 출력|構造化出力|"
                    r"structured output|claude -p|dry-run|크로스|교차 확인 안 됨|cross-check", re.I)
# 브리핑 푸터에 실릴 수 있는 CLI 메시지 (제외 사유·오류)
_vis = lambda s: re.sub(r"\{[a-z_]+\}", "", s)  # noqa: E731 — 자리표시자 이름은 독자에게 안 보임
IN_MAIL = [k for k in M if k.startswith(("r_", "e_claude", "f_", "e_send", "e_all", "e_channel", "e_saramin", "p_"))]


@pytest.mark.parametrize("lang", ["ko", "en", "ja"])
def test_briefing_strings_have_no_jargon(lang):
    bad = {k: v for k, v in T[lang].items() if JARGON.search(_vis(v))}
    assert not bad, bad
    bad = {k: M[k][lang] for k in IN_MAIL if JARGON.search(_vis(M[k][lang]))}
    assert not bad, bad


@pytest.mark.parametrize("lang", ["ko", "en", "ja"])
@pytest.mark.parametrize("country", ["kr", "us", "jp"])
def test_rendered_briefing_has_no_jargon(lang, country):
    data = sample_digest() if country == "kr" else sample_global(country, lang)
    hits, failures, stats, reminders, dropped = data
    d = build_digest(hits, failures if country != "kr" else [], stats, reminders=reminders, dropped=[], lang=lang)
    for blob in (d["subject"], d["text"], html_of(d)):
        assert not JARGON.search(blob), JARGON.search(blob).group(0)
    empty = build_digest([], [], {"threshold": 80}, lang=lang)
    assert "80" in empty["empty"] and not JARGON.search(empty["empty"])


def test_footer_counts_add_up_and_skip_zeros():
    st = {"fetched": 22, "filtered": 10, "scored": 4, "reused": 7, "score_failed": 1, "verified": 3, "threshold": 75}
    ko = foot_text(st, "ko").split("\n")
    assert ko[0] == "살펴본 공고 22건: 희망 조건과 맞지 않아 제외 10 · 새로 평가 4 · 이전에 평가한 공고 7 · 평가하지 못함 1"
    assert ko[1] == "추천 기준 75점 이상 (100점 만점) · 회사 채용 페이지 확인 3건"
    nums = [int(x) for x in re.findall(r"\d+", ko[0])]
    assert nums[0] == sum(nums[1:])
    en = foot_text({**st, "score_failed": 0, "reused": 8, "verified": 0}, "en")
    assert en == "Jobs reviewed: 22 — 10 didn't match your preferences · 4 newly scored · 8 scored earlier\nShown if scored 75+ out of 100"
    ja = foot_text({"fetched": 5, "filtered": 5, "threshold": 75}, "ja")
    assert ja.startswith("確認した求人 5件：希望条件に合わず除外 5\n") and "評価済み" not in ja


def test_english_singular():
    from jobfit.notify.i18n import t
    assert t("en", "subject", date="Nov 30", n=1).endswith("· 1 match")
    assert t("en", "subject_compact", date="Nov 30", n=1).endswith("· 1 new match")
    assert t("en", "subject", date="Nov 30", n=11).endswith("· 11 matches")
    assert t("en", "foot_counts", fetched=1) == "Jobs reviewed: 1"


def test_cli_help_and_done_line_follow_ui_language(capsys, monkeypatch):
    from jobfit import cli
    monkeypatch.setattr(cli.config, "load_yaml", lambda p: {"language": "ja"})
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    out = capsys.readouterr().out
    assert "履歴書に合う求人" in out and not re.search(r"[가-힣]", out)
    set_ui_lang("en")
    try:
        from jobfit.messages import m
        assert m("done", hits=3, reminders=1, fails=0) == "Done: 3 matches · 1 reminder · 0 issues"
    finally:
        set_ui_lang(None)
