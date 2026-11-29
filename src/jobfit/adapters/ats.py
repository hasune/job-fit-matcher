"""ATS 공식 공개 공고 API (Greenhouse · Lever · Ashby) — 인증 불필요, 문서화된 공개 GET.

- Greenhouse: https://developers.greenhouse.io/job-board.html
    GET boards-api.greenhouse.io/v1/boards/{board}/jobs[?content=true], /jobs/{id}
- Lever:      https://github.com/lever/postings-api
    GET api.lever.co/v0/postings/{site}?mode=json, /{site}/{id}
- Ashby:      https://developers.ashbyhq.com/docs/public-job-posting-api
    GET api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true

미국·캐나다·호주 테크 기업 다수가 이 ATS 를 쓰므로, 웹 검색에서 이 도메인이 나오거나 관심 기업에
`ats: greenhouse:<board>` 를 지정하면 Claude 호출 없이 정확한 원문을 가져온다.
"""
from __future__ import annotations

from ..messages import m

import html
import re
from urllib.parse import parse_qs, urlparse

from .base import AdapterError, Job
from .http import HTTPStatusError, endpoint, get_json, polite_sleep

PROVIDERS = ("greenhouse", "lever", "ashby")
_GH = lambda: endpoint("GREENHOUSE", "https://boards-api.greenhouse.io")  # noqa: E731
_LV = lambda: endpoint("LEVER", "https://api.lever.co")  # noqa: E731
_AS = lambda: endpoint("ASHBY", "https://api.ashbyhq.com")  # noqa: E731


def parse_ats_url(url: str) -> tuple[str, str, str | None] | None:
    """공고/보드 URL → (provider, board, job_id|None)."""
    u = urlparse(url)
    host, parts = u.netloc.lower(), [p for p in u.path.split("/") if p]
    if host.endswith("greenhouse.io") and parts:
        # boards.greenhouse.io/{board}/jobs/{id}, job-boards.greenhouse.io/{board}/jobs/{id}
        board = parts[0]
        jid = parts[2] if len(parts) >= 3 and parts[1] == "jobs" else None
        if host.startswith("boards-api"):
            return None
        return "greenhouse", board, jid or (parse_qs(u.query).get("gh_jid") or [None])[0]
    if host in ("jobs.lever.co", "jobs.eu.lever.co") and parts:
        return "lever", parts[0], parts[1] if len(parts) >= 2 else None
    if host == "jobs.ashbyhq.com" and parts:
        return "ashby", parts[0], parts[1] if len(parts) >= 2 else None
    return None


def parse_spec(spec: str) -> tuple[str, str]:
    """'greenhouse:stripe' → ('greenhouse', 'stripe')."""
    p, _, board = str(spec).partition(":")
    if p not in PROVIDERS or not board:
        raise ValueError(f"ats 형식은 greenhouse:<board> / lever:<site> / ashby:<board> : {spec}")
    return p, board


def _text(h: str | None) -> str:
    s = html.unescape(h or "")
    s = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "• ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def _gh(j: dict, board: str, company: str, country: str) -> Job:
    return Job(site="greenhouse", job_id=f"{board}:{j['id']}", company=j.get("company_name") or company or board,
               position=j.get("title", ""), url=j.get("absolute_url", ""),
               due=(j.get("application_deadline") or None) and str(j["application_deadline"])[:10],
               location=(j.get("location") or {}).get("name", ""), status="open", country=country,
               sections={"Description": _text(j.get("content"))[:6000]},
               apply_type="company_site", apply_url=j.get("absolute_url", ""))


def _lv(j: dict, site: str, company: str, country: str) -> Job:
    lists = "\n\n".join(f"{x.get('text', '')}\n{_text(x.get('content'))}" for x in j.get("lists") or [])
    cat = j.get("categories") or {}
    return Job(site="lever", job_id=f"{site}:{j['id']}", company=company or site, position=j.get("text", ""),
               url=j.get("hostedUrl", ""), location=cat.get("location", ""), employment_type=cat.get("commitment", ""),
               remote=(j.get("workplaceType") == "remote"), status="open", country=country,
               sections={"Description": (j.get("descriptionPlain") or "")[:3000], "Details": lists[:4000],
                         "Additional": (j.get("additionalPlain") or "")[:1000]},
               apply_type="company_site", apply_url=j.get("applyUrl") or j.get("hostedUrl", ""))


def _as(j: dict, board: str, company: str, country: str) -> Job:
    comp = ((j.get("compensation") or {}).get("compensationTierSummary")) or ""
    return Job(site="ashby", job_id=f"{board}:{j['id']}", company=company or board, position=j.get("title", ""),
               url=j.get("jobUrl", ""), location=j.get("location", ""), employment_type=j.get("employmentType", ""),
               remote=bool(j.get("isRemote")), status="open", country=country,
               sections={"Description": (j.get("descriptionPlain") or "")[:6000], "Compensation": comp},
               apply_type="company_site", apply_url=j.get("applyUrl") or j.get("jobUrl", ""))


def fetch_job(provider: str, board: str, job_id: str, *, company: str = "", country: str = "") -> Job:
    try:
        if provider == "greenhouse":
            return _gh(get_json(f"{_GH()}/v1/boards/{board}/jobs/{job_id}"),
                       board, company, country)
        if provider == "lever":
            return _lv(get_json(f"{_LV()}/v0/postings/{board}/{job_id}"), board, company, country)
        if provider == "ashby":
            for j in list_board(provider, board, company=company, country=country, raw=True):
                if j["id"] == job_id:
                    return _as(j, board, company, country)
            raise AdapterError(m("e_ashby_gone", board=board, id=job_id))
    except HTTPStatusError as e:
        raise AdapterError(f"{provider} {board}/{job_id}: HTTP {e.status}") from e
    raise AdapterError(m("e_ats_unknown", p=provider))


def list_board(provider: str, board: str, *, company: str = "", country: str = "", raw: bool = False):
    try:
        if provider == "greenhouse":
            jobs = get_json(f"{_GH()}/v1/boards/{board}/jobs?content=true")["jobs"]
            return jobs if raw else [_gh(j, board, company, country) for j in jobs]
        if provider == "lever":
            jobs = get_json(f"{_LV()}/v0/postings/{board}?mode=json")
            return jobs if raw else [_lv(j, board, company, country) for j in jobs]
        if provider == "ashby":
            jobs = [j for j in get_json(f"{_AS()}/posting-api/job-board/{board}"
                                        "?includeCompensation=true")["jobs"] if j.get("isListed", True)]
            return jobs if raw else [_as(j, board, company, country) for j in jobs]
    except HTTPStatusError as e:
        raise AdapterError(m("e_ats_board", p=provider, board=board, status=e.status)) from e
    raise AdapterError(m("e_ats_unknown", p=provider))


def keyword_match(job: Job, keywords: list[str], locations: list[str] | None = None) -> bool:
    """보드 전체 공고 중 **직무명**에 키워드가 있고 지역이 맞는 것만 (본문은 'platform' 같은 단어가 흔해 제외).
    지역 미지정이면 통과. 정밀 판단은 이후 Claude 평가가 한다."""
    hay = job.position.lower()
    if keywords and not any(k.lower() in hay for k in keywords):
        return False
    if locations:
        loc = f"{job.location} {'remote' if job.remote else ''}".lower()
        return any(l.lower() in loc for l in locations)
    return True


class ATSWatchAdapter:
    """관심 기업 중 `ats:` 가 지정된 회사의 공고를 공식 API 로 가져온다 (Claude 호출 없음)."""
    site = "ats"

    def __init__(self, companies: list[dict], *, keywords: list[str], delay=(1.0, 2.5), log=print):
        self.companies, self.keywords, self.delay, self.log = companies, keywords, delay, log
        self.problems: list[str] = []

    def fetch(self, limit: int, skip=lambda site, job_id: False) -> list[Job]:
        out: list[Job] = []
        for c in self.companies:
            provider, board = parse_spec(c["ats"])
            try:
                jobs = list_board(provider, board, company=c.get("name", ""), country=c.get("country", ""))
            except AdapterError as e:
                self.log(m("watch_failed", name=c.get("name", board), e=e))
                self.problems.append(f"{c.get('name', board)} ({provider}:{board}): {e}")
                continue
            finally:
                polite_sleep(*self.delay)
            hit = [j for j in jobs if keyword_match(j, c.get("keywords") or self.keywords, c.get("locations"))]
            new = [j for j in hit if not skip(j.site, j.job_id)]
            self.log(m("ats_board", name=c.get("name", board), provider=provider, total=len(jobs), hit=len(hit), new=len(new)))
            out += new
        return out[:limit]
