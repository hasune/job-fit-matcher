"""평가 전 로컬 하드 필터 — Claude 호출 수를 줄인다."""
from __future__ import annotations

import re

from .adapters.base import Job

EMPLOYMENT_ALIASES = {"regular": ["regular", "정규직"], "contract": ["contract", "계약직"],
                      "intern": ["intern", "인턴"], "freelance": ["freelance", "프리랜서"],
                      "contract_to_regular": ["정규직 전환"]}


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
        return "마감된 공고"
    hay = f"{job.position} {job.company} {job.employment_type}"
    for kw in prefs.get("exclude_keywords") or []:
        if kw and kw.lower() in job.position.lower():
            return f"제외 키워드: {kw}"
    for c in prefs.get("exclude_companies") or []:
        if c and c in job.company:
            return f"제외 기업: {c}"
    yrs = prefs.get("years") or {}
    lo, hi = yrs.get("min"), yrs.get("max")
    if hi is not None and job.years_from is not None and job.years_from > hi:
        return f"요구 연차 {job.years_from}년+ > 희망 최대 {hi}년"
    if lo is not None and job.years_to is not None and 0 < job.years_to < lo:
        return f"요구 연차 ~{job.years_to}년 < 희망 최소 {lo}년"
    types = prefs.get("employment_types") or []
    if types and job.employment_type:
        names = [a for t in types for a in EMPLOYMENT_ALIASES.get(t, [t])]
        if not any(n in hay for n in names):
            return f"근무형태: {job.employment_type}"
    smin = prefs.get("salary_min_manwon")
    floor = salary_floor_manwon(job.sections.get("연봉", ""))
    if smin and floor is not None and floor < smin:
        return f"연봉 {floor}만원 < 희망 {smin}만원"
    if (prefs.get("remote") == "only") and not job.remote and job.site == "wanted":
        return "원격 근무 아님"
    return None
