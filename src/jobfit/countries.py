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


STAGE_SEARCH = {
    "student": "인턴십·신입(학생 지원 가능) 공고 위주 — KR 인턴/채용연계형 인턴, JP インターン·新卒, US internship / early career",
    "new_grad": "신입·주니어 공고 위주 — KR 신입 공채·신입 수시, JP 新卒/第二新卒, US new grad / early career / entry level. 경력 3년 이상 요구 공고는 제외",
    "junior": "주니어~미드 레벨(경력 0~4년) 공고 위주",
    "mid": "미드~시니어 레벨(경력 3~8년) 공고 위주",
    "senior": "시니어 이상 IC 레벨(Senior/Staff/Principal, 책임·수석, シニア/リード) 공고 위주. 주니어·신입 공고 제외",
    "lead": "테크 리드·팀장·엔지니어링 매니저 공고 위주 (Tech Lead, Engineering Manager, 팀장, マネージャー)",
    "executive": "헤드·디렉터·VP·C레벨 공고 위주 (Head of, Director, VP, CTO, 본부장, 部長/執行役員)",
    "career_changer": "경력 전환자가 지원 가능한 공고(신입·주니어·교육 프로그램, 전이 가능한 역량 우대) 위주",
    "returning": "경력 복귀 프로그램(returnship), 유연 근무, 경력 공백 수용 공고 위주",
}


def stage_search_hint(prefs: dict) -> str:
    """검색·감시 프롬프트에 넣을 커리어 단계·레벨·트랙·제외 조건 한 덩어리."""
    lines = []
    st = prefs.get("career_stage")
    if st in STAGE_SEARCH:
        lines.append(f"- 커리어 단계: {STAGE_SEARCH[st]}")
    if prefs.get("target_level"):
        lines.append(f"- 목표 레벨: {prefs['target_level']}")
    if prefs.get("role_track") in ("ic", "manager"):
        lines.append(f"- 역할 트랙: {'개인 기여자(IC)' if prefs['role_track'] == 'ic' else '매니저'} 위주")
    ind = prefs.get("industries") or {}
    if ind.get("avoid"):
        lines.append(f"- 피할 산업: {', '.join(ind['avoid'])}")
    if prefs.get("deal_breakers"):
        lines.append(f"- 다음에 해당하면 제외: {', '.join(map(str, prefs['deal_breakers']))}")
    return "\n".join(lines) + ("\n" if lines else "")
