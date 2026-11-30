"""출력 언어별로 브리핑에 다른 언어(문자 체계)가 섞이지 않는지 검사. 데이터는 모두 가상."""
import re
from datetime import date, timedelta

import pytest

from jobfit.adapters.base import Job
from jobfit.notify.langguard import HANGUL, KANA, brief, generated, original

FORBIDDEN = {"en": (HANGUL, KANA), "ja": (HANGUL,)}


def _leaks(s: str, lang: str) -> list[str]:
    return [m.group(0) for p in FORBIDDEN[lang] for m in [p.search(s)] if m]


def _mixed_hits():
    """모델이 언어를 잘못 섞어 낸 상황을 흉내 낸 가상 공고 (예전 캐시·프롬프트 누락 재현)."""
    t = date.today()
    j1 = Job("company", "a1", "Fictional Labs (가상 회사; 별칭 주석)", "Software Architect / Tech Lead (페이지 요약상 직책명 다름)",
             "https://careers.example.com/1", location="Tokyo (풀리모트 근무 가능)", apply_type="company_site",
             apply_url="https://careers.example.com/1", country="jp")
    v1 = {"apply_channel": "company_site", "company_posting_url": j1.url, "found_on_company_site": True,
          "status": "open", "deadline": "상시", "mismatches": [], "note": "공고 페이지의 「応募する」 버튼으로 지원"}
    j2 = Job("company", "a2", "Example Corp", "Platform Engineer", "https://careers.example.org/2",
             due=(t + timedelta(days=5)).isoformat(), location="Osaka (하이브리드: 주 2일 출근)", country="jp")
    v2 = {"apply_channel": "company_site", "company_posting_url": j2.url, "found_on_company_site": True,
          "status": "open", "deadline": "", "mismatches": ["마감일 다름", "Location differs"], "note": ""}
    sc = {"score": 82, "reasons": ["Strong platform match", "한국어 이유"], "concern": "Some concern", "summary": "Summary"}
    return [{"job": j1, "score": sc, "verify": v1}, {"job": j2, "score": sc, "verify": v2}]


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_briefing_has_no_foreign_script(lang):
    from jobfit.notify.chat import discord_payloads, slack_payload, telegram_messages
    from jobfit.notify.digest import build_digest
    from jobfit.notify.email import html_of
    d = build_digest(_mixed_hits(), [], {"threshold": 75}, lang=lang)
    blobs = {"text": d["text"], "html": html_of(d), "subject": d["subject"],
             "slack": str(slack_payload(d)), "discord": str(discord_payloads(d)),
             "telegram": "\n".join(telegram_messages(d))}
    for name, s in blobs.items():
        assert not _leaks(s, lang), f"{lang}/{name}: {_leaks(s, lang)}"
    # 상시 마감은 언어별 라벨로, 원문 필드는 주석만 빠지고 남는다
    rolling = {"en": "deadline: none (open until filled)", "ja": "締切 随時"}[lang]
    assert rolling in d["text"] and "상시" not in d["text"] and "Software Architect / Tech Lead" in d["text"] and "Tokyo" in blobs["html"]
    assert "Location differs" in d["text"] and "Strong platform match" in d["text"]


@pytest.mark.parametrize("lang,country", [("en", "us"), ("en", "jp"), ("ja", "jp"), ("ja", "us"), ("en", "au")])
def test_sample_global_is_clean(lang, country):
    from jobfit.notify.digest import build_digest
    from jobfit.notify.email import html_of
    from jobfit.notify.sample import sample_global
    hits, failures, stats, reminders, dropped = sample_global(country, lang)
    d = build_digest(hits, [], stats, reminders=reminders, lang=lang)
    blob = d["text"] + html_of(d)
    # 회사명·직무명·근무지는 원문 표기 그대로가 정상(일본 공고의 カナ 등) → 그 외 문구만 검사
    for h in hits + list(reminders):
        j = h["job"]
        for f in (j.company, j.position, j.location):
            for x in sorted({f, original(f, lang), brief(original(f, lang))}, key=len, reverse=True):
                if x:
                    blob = blob.replace(x, "").replace(x.replace("&", "&amp;"), "")
    assert not _leaks(blob, lang)


def test_original_fields_keep_native_text():
    # 원문이 그 언어면 그대로 (한국 회사의 한국어 직무명을 일본어 브리핑으로 받는 경우)
    assert original("백엔드 개발자 (경력 5년)", "ja") == "백엔드 개발자 (경력 5년)"
    assert original("サンプル株式会社 (Sample Inc.; 가상 출향(出向))", "ja") == "サンプル株式会社"
    assert original("Engineer (풀리모트)", "ko") == "Engineer (풀리모트)"  # ko 는 제한 없음
    assert generated("「応募する」 버튼으로 지원", "ja") == ""
    assert generated("「応募する」ボタンから応募", "ja") == "「応募する」ボタンから応募"
    assert brief("サンプル株式会社 (Sample Inc.)") == "サンプル株式会社"


def test_lead_note_and_deadline_localized():
    from jobfit.notify.digest import _verify_deadline
    from jobfit.pipeline import _lead_note
    assert _verify_deadline("상시", "ja") == "随時" and _verify_deadline("rolling", "en") == "none (open until filled)"
    assert _verify_deadline("상시", "ko") == "상시" and _verify_deadline("2026-12-24", "en") == "Dec 24 (Thu)"
    assert _verify_deadline("", "ja") == "記載なし"
    n = _lead_note("https://www.saramin.co.kr/zf_user/jobs/view?rec_idx=1", "ja")
    assert not HANGUL.search(n) and "saramin.co.kr" in n
    assert "사람인" in _lead_note("https://www.saramin.co.kr/x", "ko")


@pytest.mark.parametrize("lang,word", [("en", "English"), ("ja", "日本語"), ("ko", "한국어")])
def test_extract_prompts_carry_output_language(monkeypatch, lang, word):
    from jobfit.adapters import watch, websearch
    seen = []

    def fake_ask(prompt, schema, **kw):
        seen.append(prompt)
        return {"is_job_posting": False, "postings": []}
    monkeypatch.setattr(websearch, "ask_json", fake_ask)
    monkeypatch.setattr(watch, "ask_json", fake_ask)
    prefs = {"language": lang}
    ad = websearch.WebSearchAdapter(keywords=["k"], prefs=prefs, model="m", claude_bin="c", country="us")
    ad.extract("https://careers.example.com/1", {"company": "X", "position": "Y"})
    ad.resolve_lead({"url": "https://www.linkedin.com/jobs/view/1", "company": "X", "position": "Y"})
    watch.WatchAdapter(["X"], keywords=["k"], prefs=prefs, model="m", claude_bin="c", country="us").check({"name": "X"})
    assert len(seen) == 3 and all(f"{word}로만" in p for p in seen)
    assert all(re.search("번역·별칭·괄호 주석을 붙이지 않는다", p) for p in seen)


def test_verify_prompt_carries_output_language(monkeypatch):
    from jobfit import verify
    seen = []
    monkeypatch.setattr(verify, "ask_json", lambda prompt, schema, **kw: seen.append(prompt) or {})
    verify.verify_job(Job("lead", "1", "X", "Y", "https://example.com/1"), model="m", claude_bin="c", lang="ja")
    assert "日本語로만" in seen[0] and "상시" not in seen[0]
