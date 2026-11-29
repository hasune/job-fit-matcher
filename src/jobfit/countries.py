"""국가 팩: 국가별 검색 출처·단서 플랫폼·검색 언어.

국가와 무관한 핵심(프로필·평가·교차 확인·브리핑·채널)은 공통이고, 여기서는 '어디서 찾을지'만 다르다.
새 국가는 COUNTRIES 에 항목을 추가하면 된다.
"""
from __future__ import annotations

from .messages import m

COUNTRIES = {
    "kr": {
        "search_lang": "한국어",
        "label": "한국",
        "sources": "site:wanted.co.kr/wd, 회사 공식 채용 사이트(careers·recruit·채용), greetinghr, ninehire, "
                   "피플앤잡(외국계), 리멤버, 잡코리아, 사람인, 점핏, 링크드인, 인디드",
        "ats_hint": "greetinghr.com, ninehire.com",
    },
    "us": {
        "search_lang": "English",
        "label": "United States",
        "sources": "company careers pages, boards.greenhouse.io / job-boards.greenhouse.io, jobs.lever.co, "
                   "jobs.ashbyhq.com, Workday (myworkdayjobs.com), LinkedIn, Indeed, Glassdoor, Wellfound, "
                   "Built In, Hacker News 'Who is hiring'",
        "ats_hint": "greenhouse, lever, ashby, myworkdayjobs.com, smartrecruiters",
    },
    "ca": {
        "search_lang": "English (or French for Québec)",
        "label": "Canada",
        "sources": "company careers pages, boards.greenhouse.io, jobs.lever.co, jobs.ashbyhq.com, Workday, "
                   "LinkedIn, Indeed Canada, Glassdoor, Job Bank (jobbank.gc.ca)",
        "ats_hint": "greenhouse, lever, ashby, myworkdayjobs.com",
    },
    "au": {
        "search_lang": "English",
        "label": "Australia",
        "sources": "company careers pages, boards.greenhouse.io, jobs.lever.co, jobs.ashbyhq.com, Workday, "
                   "SEEK, LinkedIn, Indeed Australia, Jora",
        "ats_hint": "greenhouse, lever, ashby, myworkdayjobs.com",
    },
    "jp": {
        "search_lang": "日本語 (英語の求人も可)",
        "label": "日本",
        "sources": "企業の採用ページ, HERP (herp.careers), HRMOS, talentio, Greenhouse/Lever/Ashby, "
                   "doda, リクナビNEXT, ビズリーチ, Green, Wantedly, LinkedIn, Indeed Japan",
        "ats_hint": "herp.careers, hrmos.co, open.talentio.com, greenhouse, lever",
    },
}

# 공고 페이지를 직접 열지 않고 검색 단서로만 쓰는 플랫폼 (도메인 → 표시명)
LEAD_DOMAINS = {
    # 한국
    "saramin.co.kr": "사람인", "jobkorea.co.kr": "잡코리아", "rememberapp.co.kr": "리멤버",
    "remember.co.kr": "리멤버", "jobplanet.co.kr": "잡플래닛", "rocketpunch.com": "로켓펀치",
    "catch.co.kr": "캐치", "programmers.co.kr": "프로그래머스", "incruit.com": "인크루트",
    "albamon.com": "알바몬", "wanted.co.kr": "원티드",
    # 글로벌
    "linkedin.com": "LinkedIn", "indeed.com": "Indeed", "glassdoor.com": "Glassdoor",
    "glassdoor.ca": "Glassdoor", "glassdoor.com.au": "Glassdoor", "ziprecruiter.com": "ZipRecruiter",
    "monster.com": "Monster", "wellfound.com": "Wellfound", "builtin.com": "Built In",
    "dice.com": "Dice", "simplyhired.com": "SimplyHired", "jobbank.gc.ca": "Job Bank",
    "seek.com.au": "SEEK", "jora.com": "Jora",
    # 일본
    "doda.jp": "doda", "rikunabi.com": "リクナビ", "bizreach.jp": "ビズリーチ", "mynavi.jp": "マイナビ",
    "en-japan.com": "エン転職", "green-japan.com": "Green", "wantedly.com": "Wantedly", "type.jp": "type",
    "hellowork.mhlw.go.jp": "ハローワーク",
}

# robots.txt 가 공고 상세를 AI 에이전트에 명시적으로 허용하는 플랫폼 → 공고 1페이지만 읽음
FETCHABLE_PLATFORMS = {"peoplenjob.com": ("피플앤잡", "/jobs/")}


def country_codes(prefs: dict) -> list[str]:
    raw = prefs.get("countries") or ["kr"]
    codes = list(raw.keys()) if isinstance(raw, dict) else list(raw)
    bad = [c for c in codes if c not in COUNTRIES]
    if bad:
        raise SystemExit(m("bad_country", bad=bad, ok=", ".join(COUNTRIES)))
    return codes


def country_cfg(prefs: dict, code: str) -> dict:
    """국가별 설정. countries 가 dict 면 그 안의 값, 아니면 최상위 값(한국 기본)을 쓴다."""
    raw = prefs.get("countries")
    own = (raw.get(code) or {}) if isinstance(raw, dict) else {}
    base_locs = prefs.get("locations") if code == "kr" else None
    return {
        "locations": own.get("locations") or base_locs or [],
        "keywords": own.get("keywords") or prefs.get("keywords") or [],
        "salary_min": own.get("salary_min"),
        "watch_companies": own.get("watch_companies") or [],
    }
