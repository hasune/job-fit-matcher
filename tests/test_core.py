import json
from datetime import date, timedelta

from jobfit.adapters.base import Job
from jobfit.adapters.saramin import parse_job
from jobfit.adapters.wanted import parse_detail, read_ids
from jobfit.filters import reject_reason, salary_floor_manwon
from jobfit.notify.email import render

WANTED_HTML = '<script id="__NEXT_DATA__" type="application/json">' + json.dumps({"props": {"pageProps": {"initialData": {
    "position": "MLOps 엔지니어", "company": {"company_name": "예시회사"}, "due_time": "2026-12-15",
    "address": {"location": "서울", "district": "강남구"}, "career": {"annual_from": 5, "annual_to": 10},
    "employment_type": "regular", "is_remote_work": False, "status": "active",
    "main_tasks": "• 학습 파이프라인​ 운영", "requirements": "• Kubernetes"}}}}) + "</script>"

SARAMIN_JOB = {
    "url": "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=1", "active": 1, "id": "1",
    "company": {"detail": {"href": "x", "name": "예시전자"}},
    "position": {"title": "AI 플랫폼 아키텍트", "location": {"code": "101000", "name": "서울 &gt; 강남구"},
                 "job-type": {"code": "1", "name": "정규직"}, "job-mid-code": {"code": "2", "name": "IT개발·데이터"},
                 "experience-level": {"code": 2, "min": 7, "max": 0, "name": "경력7년↑"},
                 "required-education-level": {"code": "0", "name": "학력무관"}},
    "keyword": "MLOps,Kubernetes", "salary": {"code": "18", "name": "6,000만원 이상"},
    "expiration-timestamp": str(int(__import__("time").time()) + 30 * 86400), "close-type": {"code": "1", "name": "접수마감일"},
}


def test_wanted_parse():
    j = parse_detail("123", WANTED_HTML)
    assert (j.company, j.position, j.due, j.years_from) == ("예시회사", "MLOps 엔지니어", "2026-12-15", 5)
    assert "​" not in j.sections["주요업무"]


def test_wanted_read_ids(tmp_path):
    f = tmp_path / "u.txt"
    f.write_text("https://www.wanted.co.kr/wd/12345?x=1\n# 주석 https://www.wanted.co.kr/wd/9\n67890\n", "utf-8")
    assert read_ids(f) == ["12345", "67890"]


def test_saramin_parse():
    j = parse_job(SARAMIN_JOB)
    assert j.company == "예시전자" and j.years_from == 7 and j.years_to is None
    assert j.location == "서울 > 강남구" and j.due and j.status == "open"
    assert parse_job({**SARAMIN_JOB, "close-type": {"code": "3", "name": "상시"}}).due is None


def test_salary():
    assert salary_floor_manwon("6,000만원 이상") == 6000
    assert salary_floor_manwon("8,000~9,000만원") == 8000
    assert salary_floor_manwon("1억원이상") == 10000
    assert salary_floor_manwon("회사내규에 따름") is None


def test_filters():
    j = parse_job(SARAMIN_JOB)
    assert reject_reason(j, {"salary_min_manwon": 6000, "years": {"min": 5, "max": 15},
                             "employment_types": ["regular"]}) is None
    assert "연봉" in reject_reason(j, {"salary_min_manwon": 7000})
    assert "경력 7년 이상" in reject_reason(j, {"years": {"max": 5}})
    # 상한 필드(years_to)는 신뢰하지 않음: 0~1년으로 표기돼도 제외하지 않는다
    assert reject_reason(Job("wanted", "1", "A", "Lead", "u", years_from=0, years_to=1), {"years": {"min": 7}}) is None
    assert "제외" in reject_reason(j, {"exclude_keywords": ["아키텍트"]})


def test_render_urgent_and_failure():
    soon = (date.today() + timedelta(days=2)).isoformat()
    jobs = [{"job": Job("wanted", "1", "A사", "포지션", "u", due=soon),
             "score": {"score": 80, "reasons": ["r1"], "concern": "c", "summary": "s"}},
            {"job": Job("saramin", "2", "B사", "포지션2", "u2", due=None),
             "score": {"score": 90, "reasons": ["r"], "concern": "c", "summary": "s"}}]
    subj, text, html = render(jobs, ["사람인: 오류"], {"threshold": 75})
    assert "마감 임박" in subj and "오류 1건" in subj
    assert text.index("A사") < text.index("B사")  # 임박 공고 우선
    assert "예고 없이" in text


def test_closed_and_inputs(tmp_path):
    from jobfit.documents import collect
    (tmp_path / "resume.md").write_text("이력서", "utf-8")
    (tmp_path / "wanted_urls.txt").write_text("https://www.wanted.co.kr/wd/1", "utf-8")
    assert [p.name for p, _ in collect([tmp_path])] == ["resume.md"]
    assert reject_reason(Job("wanted", "1", "A", "B", "u", status="close"), {}) == "마감된 공고"


def test_dday_and_digest_sections():
    from jobfit.notify.email import dday
    t = date.today()
    assert dday(t.isoformat()) == "D-DAY"
    assert dday((t + timedelta(days=1)).isoformat()) == "D-1"
    assert dday(None) == "상시"
    sc = {"score": 88, "reasons": ["r"], "concern": "c", "summary": "s"}
    ext = Job("wanted", "9", "C사", "아키텍트", "https://www.wanted.co.kr/wd/9",
              due=(t + timedelta(days=10)).isoformat(), apply_type="company_site", apply_url="https://c.career/1")
    v = {"apply_channel": "company_site", "company_posting_url": "https://c.career/1", "found_on_company_site": True,
         "status": "open", "deadline": (t + timedelta(days=8)).isoformat(), "mismatches": ["마감일: 플랫폼 D-10, 회사 D-8"], "note": "회원가입 필요"}
    rem = Job("saramin", "8", "D사", "MLOps", "u8", due=(t + timedelta(days=1)).isoformat())
    subj, text, html = render([{"job": ext, "score": sc, "verify": v}], [], {"threshold": 75},
                              reminders=[{"job": rem, "score": sc, "reminder": True}])
    assert "D-1" in subj
    assert text.index("마감 임박") < text.index("오늘의 추천")
    assert "회사 사이트에서 지원 → https://c.career/1" in text
    assert "⚠ 회사 채용 페이지와 내용이 다릅니다" in text and "다시 알림" in text and "공고 원문" in text


def test_launchd_plist(tmp_path):
    import plistlib
    from jobfit.schedule import build_plist
    from jobfit.schedule import parse_times
    d = plistlib.loads(build_plist(tmp_path, parse_times(["18:30", "08:00"])))
    assert d["StartCalendarInterval"] == [{"Hour": 8, "Minute": 0}, {"Hour": 18, "Minute": 30}]
    assert d["ProgramArguments"][-1].endswith(" run jobfit run")  # uv 절대 경로 (Windows는 uv.EXE)


def test_websearch_classify():
    from jobfit.adapters.websearch import classify, company_job_id, platform_name
    assert classify("https://www.wanted.co.kr/wd/123?utm=x") == "wanted"
    assert classify("https://www.wanted.co.kr/search?query=a") == "skip"
    assert classify("https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=1") == "lead"
    assert classify("https://kr.indeed.com/viewjob?jk=1") == "lead"
    assert classify("https://career.rememberapp.co.kr/job/posting/1") == "lead"
    assert classify("https://www.peoplenjob.com/jobs/123") == "fetchable"
    assert classify("https://www.peoplenjob.com/jobs?q=a") == "skip"
    assert classify("https://career.hyundai-autoever.com/ko/o/12345") == "fetchable"
    assert classify("https://notsaramin.co.kr.evil.com/x") == "fetchable"  # 접미사 위장 도메인은 플랫폼 아님
    assert platform_name("https://kr.indeed.com/viewjob?jk=1") == "Indeed"
    assert company_job_id("https://a.greetinghr.com/o/1?utm_medium=x") == company_job_id("https://a.greetinghr.com/o/1")


def test_effective_due_uses_earlier_company_deadline():
    from jobfit.notify.email import effective_due
    j = Job("wanted", "1", "A", "B", "u", due="2026-12-11")
    assert effective_due(j, {"deadline": "2026-12-04"}) == "2026-12-04"
    assert effective_due(j, {"deadline": "상시"}) == "2026-12-11"
    assert effective_due(Job("wanted", "2", "A", "B", "u"), {"deadline": "2026-12-01"}) == "2026-12-01"


def test_chat_renderers_limits():
    from jobfit.notify.chat import discord_payloads, slack_payload, telegram_messages
    from jobfit.notify.digest import build_digest
    from jobfit.notify.sample import sample_digest
    hits, failures, stats, reminders, dropped = sample_digest()
    many = [{**h, "job": Job(h["job"].site, f"{i}", h["job"].company, h["job"].position, h["job"].url,
                             due=h["job"].due)} for i in range(14) for h in hits[:1]]
    d = build_digest(hits + many, failures, stats, reminders=reminders, dropped=dropped)
    sp = slack_payload(d)
    assert len(sp["blocks"]) <= 50 and sp["text"].startswith("[job-fit]")
    dp = discord_payloads(d)
    assert all(len(p.get("embeds", [])) <= 10 for p in dp) and sum(len(p.get("embeds", [])) for p in dp) == 20
    tm = telegram_messages(d)
    assert all(len(m) <= 4096 for m in tm) and len(tm) >= 2


def test_compact_digest_has_no_reminders():
    from jobfit.notify.digest import build_digest
    from jobfit.notify.sample import sample_digest
    hits, failures, stats, reminders, dropped = sample_digest()
    d = build_digest(hits, failures, stats, reminders=reminders, dropped=dropped, compact=True)
    assert d["title"] == "새 추천 공고" and not any(c["reminder"] for _, _, cs in d["sections"] for c in cs)


def test_html_style_attributes_not_broken():
    from jobfit.notify.digest_html import FONT
    assert "'" not in FONT and '"' not in FONT


def test_company_job_id_keeps_query_ids():
    from jobfit.adapters.websearch import company_job_id
    a = company_job_id("https://toss.im/career/job-detail?job_id=1")
    b = company_job_id("https://toss.im/career/job-detail?job_id=2")
    assert a != b
    assert a == company_job_id("https://toss.im/career/job-detail/?utm_source=x&job_id=1")


def test_pending_hits(tmp_path):
    from jobfit.store import Store
    st = Store(tmp_path / "t.db")
    j = Job("wanted", "1", "A", "B", "u")
    st.upsert_job(j)
    st.save_score("wanted", "1", {"score": 90, "reasons": ["r"], "concern": "c"})
    assert len(st.pending_hits(75)) == 1
    st.mark_sent([("wanted", "1")])
    assert st.pending_hits(75) == []


def test_global_employment_and_i18n():
    from jobfit.notify.digest import build_digest
    from jobfit.notify.sample import sample_global
    assert reject_reason(Job("lever", "1", "A", "B", "u", employment_type="Full-time", country="us"),
                         {"employment_types": ["regular"]}) is None
    assert reject_reason(Job("company", "1", "A", "B", "u", employment_type="正社員", country="jp"),
                         {"employment_types": ["regular"]}) is None
    for country in ("us", "ca", "au", "jp"):
        for lang in ("ko", "en", "ja"):
            d = build_digest(*sample_global(country, lang)[:3], lang=lang)
            assert d["lang"] == lang and d["counts"]["hits"] == 4


def test_ats_url_parsing():
    from jobfit.adapters.ats import parse_ats_url, parse_spec
    assert parse_ats_url("https://boards.greenhouse.io/stripe/jobs/123") == ("greenhouse", "stripe", "123")
    assert parse_ats_url("https://job-boards.greenhouse.io/acme/jobs/9?gh_src=x") == ("greenhouse", "acme", "9")
    assert parse_ats_url("https://jobs.lever.co/palantir/abc-123") == ("lever", "palantir", "abc-123")
    assert parse_ats_url("https://jobs.ashbyhq.com/ramp/uuid-1") == ("ashby", "ramp", "uuid-1")
    assert parse_ats_url("https://jobs.lever.co/palantir") == ("lever", "palantir", None)
    assert parse_ats_url("https://example.com/careers") is None
    assert parse_spec("greenhouse:stripe") == ("greenhouse", "stripe")


def test_messages_complete_in_all_languages():
    from jobfit.messages import M
    from jobfit.notify.i18n import T
    for key, row in M.items():
        assert set(row) == {"ko", "en", "ja"}, key
    for lang in ("ko", "ja"):
        assert set(T[lang]) == set(T["en"]), lang


def test_unknown_employment_type_passes():
    for et in ("명시 없음", "not specified", "不明", "Full-time"):
        assert reject_reason(Job("company", "1", "A", "B", "u", employment_type=et), {"employment_types": ["regular"]}) is None
    assert reject_reason(Job("company", "1", "A", "B", "u", employment_type="Contract"),
                         {"employment_types": ["regular"]}) is not None


def test_stage_weights_and_deal_breaker_cap(monkeypatch):
    from jobfit import scoring
    assert all(sum(w) == 100 for w in scoring.STAGE_WEIGHTS.values())
    assert "new_grad" in scoring.rubric("new_grad") and "35%" in scoring.rubric("new_grad")
    fake = {"score": 88, "breakdown": {}, "reasons": ["r"], "concern": "c", "summary": "s",
            "deal_breaker": "포괄임금제", "must_have_missing": []}
    monkeypatch.setattr(scoring, "ask_json", lambda *a, **k: dict(fake))
    out = scoring.score_job(Job("wanted", "1", "A", "B", "u"), {}, {"deal_breakers": ["포괄임금제"]},
                            model="x", claude_bin="x")
    assert out["score"] == 40 and out["concern"].startswith("포괄임금제")


def test_example_preferences_load():
    import yaml
    from jobfit.countries import country_codes
    for p in ("preferences.example.yaml", "examples/preferences.ko.yaml", "examples/preferences.newgrad.ko.yaml"):
        d = yaml.safe_load(open(p, encoding="utf-8"))
        assert country_codes(d) and d.get("career_stage")
