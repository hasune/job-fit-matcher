"""관심 기업 감시: preferences.watch_companies 의 회사 공식 채용 페이지를 매 실행마다 직접 확인한다.

플랫폼에 늦게 올라오거나 하루 만에 내려가는 공고를 회사 사이트에서 바로 잡기 위한 소스.
회사당 Claude 호출 1회(WebSearch/WebFetch 만 허용, 로그인·지원 없음).
"""
from __future__ import annotations

from ..claude import ClaudeError, ask_json
from .base import Job
from .websearch import EXTRACT_PROPS, NO_PLATFORM, SYSTEM, job_from_extract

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
                 log=print):
        # 항목: "현대오토에버" 또는 {"name": "현대오토에버", "careers_url": "https://..."}
        self.companies = [c if isinstance(c, dict) else {"name": str(c)} for c in companies]
        self.keywords, self.prefs = keywords, prefs
        self.model, self.claude_bin, self.log = model, claude_bin, log

    def check(self, c: dict) -> list[Job]:
        hint = f"공식 채용 페이지: {c['careers_url']}\n" if c.get("careers_url") else ""
        prompt = (
            f"{NO_PLATFORM}\n"
            f"'{c['name']}' 의 공식 채용 페이지에서 현재 진행 중인 공고 중 아래 조건에 맞는 것을 최대 5건 찾아 정리하라.\n"
            f"{hint}- 키워드: {', '.join(self.keywords)}\n"
            f"- 희망 방향: {(self.prefs.get('direction') or '').strip()}\n"
            "공식 채용 페이지는 회사 자체 careers/recruit 사이트나 회사가 쓰는 ATS(그리팅·나인하이어·Workday 등)다. "
            "조건에 맞는 공고가 없으면 postings 는 빈 배열. 각 공고의 url 은 공고 상세 페이지 URL."
        )
        out = ask_json(prompt, WATCH_SCHEMA, model=self.model, claude_bin=self.claude_bin, system=SYSTEM,
                       tools=("WebSearch", "WebFetch"), max_turns=14, timeout=480)
        return [job_from_extract(d, fallback_url=out.get("careers_url", ""), hint={"company": c["name"]})
                for d in out.get("postings", []) if d.get("position")]

    def fetch(self, limit: int, skip=lambda job_id: False) -> list[Job]:
        jobs: list[Job] = []
        for c in self.companies:
            if len(jobs) >= limit:
                break
            self.log(f"  관심 기업 확인: {c['name']}")
            try:
                found = self.check(c)
            except ClaudeError as e:
                self.log(f"  실패 {c['name']}: {e}")
                continue
            new = [j for j in found if not skip(j.job_id)]
            self.log(f"    진행 중 {len(found)}건 (신규 {len(new)})")
            jobs += new
        return jobs[:limit]
