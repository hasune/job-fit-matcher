"""평가 전 로컬 하드 필터 — Claude 호출 수를 줄인다."""
from __future__ import annotations

from .messages import m

import re
from datetime import date

from .adapters.base import Job

EMPLOYMENT_ALIASES = {
    "regular": ["regular", "정규직", "full-time", "full time", "fulltime", "permanent", "正社員", "正規"],
    "contract": ["contract", "계약직", "契約社員", "fixed-term", "temporary"],
    "intern": ["intern", "인턴", "インターン"],
    "freelance": ["freelance", "프리랜서", "contractor", "業務委託"],
    "contract_to_regular": ["정규직 전환", "contract-to-hire", "正社員登用"],
}


def salary_floor_manwon(text: str) -> int | None:
    """'6,000만원 이상' → 6000, '8,000~9,000만원' → 8000, '1억원이상' → 10000, 내규 등 → None."""
    if not text:
        return None
    t = text.replace(",", "").replace(" ", "")
    if "억" in t:
        m = re.search(r"(\d+)억", t)
        return int(m.group(1)) * 10000 if m else None
    m = re.search(r"(\d{3,5})(?:~\d+)?만원", t)
    return int(m.group(1)) if m else None


def reject_reason(job: Job, prefs: dict) -> str | None:
    if job.status == "close":
        return m("r_closed")
    if job.due and job.due < date.today().isoformat():  # 마감일이 지난 공고(플랫폼 상태가 '진행 중'이어도)
        return m("r_closed")
    hay = f"{job.position} {job.company} {job.employment_type}".lower()
    for kw in prefs.get("exclude_keywords") or []:
        if kw and kw.lower() in job.position.lower():
            return m("r_keyword", kw=kw)
    for c in prefs.get("exclude_companies") or []:
        if c and c in job.company:
            return m("r_company", c=c)
    yrs = prefs.get("years") or {}
    hi = yrs.get("max")
    if hi is not None and job.years_from is not None and job.years_from > hi:
        return m("r_years", y=job.years_from, max=hi)
    # 요구 연차 상한(years_to)은 플랫폼 구조화 필드가 본문과 다른 경우가 많아(예: 필드 0~1년, 본문 9년+)
    # 하드 필터에 쓰지 않는다. 레벨 판단은 본문을 읽는 Claude 평가에 맡긴다.
    types = prefs.get("employment_types") or []
    if types and job.employment_type:
        # 다른 근무형태로 '명시된' 경우만 제외. 미기재·불명("명시 없음", "not specified")은 통과.
        wanted = [a.lower() for t in types for a in EMPLOYMENT_ALIASES.get(t, [t])]
        others = [a.lower() for t, al in EMPLOYMENT_ALIASES.items() if t not in types for a in al]
        et = job.employment_type.lower()
        if not any(n in et for n in wanted) and any(n in et for n in others):
            return m("r_employment", t=job.employment_type)
    smin = prefs.get("salary_min_manwon")
    floor = salary_floor_manwon(job.sections.get("연봉", ""))
    if smin and floor is not None and floor < smin:
        return m("r_salary", s=floor, min=smin)
    if (prefs.get("remote") == "only") and not job.remote and job.site == "wanted":
        return m("r_remote")
    return None
