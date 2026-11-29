"""관심 기업 감시: preferences.watch_companies 의 회사 공식 채용 페이지를 매 실행마다 직접 확인한다.

플랫폼에 늦게 올라오거나 하루 만에 내려가는 공고를 회사 사이트에서 바로 잡기 위한 소스.
회사당 Claude 호출 1회(WebSearch/WebFetch 만 허용, 로그인·지원 없음).
"""
from __future__ import annotations

from ..messages import m

from ..claude import ClaudeError, ask_json
from .base import Job
from ..countries import COUNTRIES, stage_search_hint
from . import ats
from .base import AdapterError
from .websearch import EXTRACT_PROPS, NO_PLATFORM, SYSTEM, classify, job_from_extract, output_rule

WATCH_SCHEMA = {
    "type": "object",
    "properties": {
        "careers_url": {"type": "string", "description": "확인한 공식 채용 페이지 URL, 못 찾으면 빈 문자열"},
        "postings": {"type": "array", "maxItems": 5,
                     "items": {"type": "object", "properties": EXTRACT_PROPS, "required": list(EXTRACT_PROPS)}},
    },
    "required": ["careers_url", "postings"],
}


class WatchAdapter:
    site = "watch"

    def __init__(self, companies: list, *, keywords: list[str], prefs: dict, model: str, claude_bin: str,
                 log=print, country: str = "kr"):
        # 항목: "현대오토에버" 또는 {"name": "현대오토에버", "careers_url": "https://..."}
        self.companies = [c if isinstance(c, dict) else {"name": str(c)} for c in companies]
        self.keywords, self.prefs = keywords, prefs
        self.model, self.claude_bin, self.log, self.country = model, claude_bin, log, country
        self.site = "watch" if country == "kr" else f"watch-{country}"
        self.problems: list[str] = []

    def check(self, c: dict) -> list[Job]:
        hint = f"공식 채용 페이지: {c['careers_url']}\n" if c.get("careers_url") else ""
        prompt = (
            f"{NO_PLATFORM}\n"
            f"'{c['name']}' 의 공식 채용 페이지에서 현재 진행 중인 공고 중 아래 조건에 맞는 것을 최대 5건 찾아 정리하라.\n"
            f"{hint}- 키워드: {', '.join(self.keywords)}\n"
            f"- 희망 방향: {(self.prefs.get('direction') or '').strip()}\n"
            f"{stage_search_hint(self.prefs)}"
            f"공식 채용 페이지는 회사 자체 careers/recruit 사이트나 회사가 쓰는 ATS({COUNTRIES[self.country]['ats_hint']})다. "
            "조건에 맞는 공고가 없으면 postings 는 빈 배열. 각 공고의 url 은 공고 상세 페이지 URL."
            f"{output_rule(self.prefs)}"
        )
        out = ask_json(prompt, WATCH_SCHEMA, model=self.model, claude_bin=self.claude_bin, system=SYSTEM,
                       tools=("WebSearch", "WebFetch"), max_turns=14, timeout=480, kind="watch")
        jobs = []
        for d in out.get("postings", []):
            if not d.get("position"):
                continue
            if classify(d.get("url", "")) == "ats":  # ATS 공고면 공식 API 원문으로 교체
                try:
                    p_, b_, j_ = ats.parse_ats_url(d["url"])
                    jobs.append(ats.fetch_job(p_, b_, j_, company=c["name"], country=self.country))
                    continue
                except AdapterError:
                    pass
            jobs.append(job_from_extract(d, fallback_url=out.get("careers_url", ""), hint={"company": c["name"]},
                                         country=self.country))
        return jobs

    def fetch(self, limit: int, skip=lambda job_id: False) -> list[Job]:
        jobs: list[Job] = []
        for c in self.companies:
            if len(jobs) >= limit:
                break
            self.log(m("watch_check", name=c["name"]))
            try:
                found = self.check(c)
            except ClaudeError as e:
                self.log(m("watch_failed", name=c["name"], e=e))
                self.problems.append(f"{self.site}: {c['name']} — {e}")
                continue
            new = [j for j in found if not skip(j.job_id)]
            self.log(m("watch_found", n=len(found), new=len(new)))
            jobs += new
        return jobs[:limit]
