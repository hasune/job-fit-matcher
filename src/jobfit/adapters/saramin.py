"""사람인 오픈 API 어댑터 (https://oapi.saramin.co.kr/guide/job-search).

- 공식 API만 사용, 공고 상세 페이지는 수집하지 않는다(v0.1).
- 한도: 1일 최대 500회(문서 기준). 실행당 호출은 키워드 수 이하로 제한.
- access-key 는 .env 의 SARAMIN_API_KEY. 타인 공유 금지(API 이용 주의사항).
"""
from __future__ import annotations

from ..messages import m

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from .base import AdapterError, Job
from .http import HTTPStatusError, endpoint, get_json, polite_sleep

KST = timezone(timedelta(hours=9))
ENDPOINT = "https://oapi.saramin.co.kr/job-search"
LOC_CODES = {"seoul": "101000", "gyeonggi": "102000", "incheon": "108000", "busan": "106000",
             "daegu": "104000", "daejeon": "105000", "gwangju": "103000", "ulsan": "107000",
             "sejong": "118000", "gangwon": "109000", "jeju": "116000", "all": ""}
JOB_TYPES = {"regular": "1", "contract": "2", "intern": "4", "freelance": "9",
             "contract_to_regular": "10"}
ERRORS = {1: "access-key 미입력", 2: "유효하지 않은 access-key", 3: "잘못된 파라미터",
          4: "일일 호출 한도 초과", 99: "기타 오류"}


def _date(ts) -> str | None:
    try:
        # 사람인 마감 시각은 한국 기준 → 실행 환경 타임존(해외 사용자·CI)과 무관하게 KST 날짜로
        return datetime.fromtimestamp(int(ts), KST).date().isoformat()
    except (TypeError, ValueError):
        return None


def parse_job(j: dict) -> Job:
    pos = j.get("position") or {}
    exp = pos.get("experience-level") or {}
    close = (j.get("close-type") or {}).get("code")
    due = None if str(close) in {"2", "3", "4"} else _date(j.get("expiration-timestamp"))
    name = lambda d: (d or {}).get("name", "")  # noqa: E731
    sections = {
        "직무": name(pos.get("job-code")) or name(pos.get("job-mid-code")),
        "키워드": j.get("keyword", ""),
        "산업": name(pos.get("industry")),
        "경력": name(exp),
        "학력": name(pos.get("required-education-level")),
        "근무형태": name(pos.get("job-type")),
        "연봉": name(j.get("salary")),
        "마감형태": name(j.get("close-type")),
        "참고": "사람인 API 메타데이터 기준(공고 본문 미포함)",
    }
    return Job(
        site="saramin",
        job_id=str(j.get("id")),
        company=((j.get("company") or {}).get("detail") or {}).get("name", ""),
        position=pos.get("title", ""),
        url=j.get("url", ""),
        due=due,
        location=name(pos.get("location")).replace("&gt;", ">"),
        years_from=int(exp["min"]) if str(exp.get("min", "")).isdigit() else None,
        years_to=int(exp["max"]) if str(exp.get("max", "")).isdigit() and int(exp["max"]) > 0 else None,
        employment_type=name(pos.get("job-type")),
        status="open" if str(j.get("active")) == "1" else "close",
        sections={k: v for k, v in sections.items() if v},
    )


class SaraminAdapter:
    site = "saramin"

    def __init__(self, api_key: str, *, keywords: list[str], locations=("all",),
                 job_types=(), days: int = 7, per_query: int = 50, delay=(1.0, 3.0), log=print):
        if not api_key:
            raise AdapterError(m("e_saramin_key"))
        self.api_key = api_key
        self.keywords = keywords or [""]
        self.locations = [LOC_CODES.get(l, l) for l in locations if LOC_CODES.get(l, l)]
        self.job_types = [JOB_TYPES.get(t, t) for t in job_types]
        self.days = days
        self.per_query = min(per_query, 110)
        self.delay = delay
        self.log = log

    def _params(self, kw: str) -> dict:
        p = {"access-key": self.api_key, "keywords": kw, "sort": "pd", "count": self.per_query,
             "start": 0, "fields": "posting-date,expiration-date",
             "published_min": (datetime.now() - timedelta(days=self.days)).strftime("%Y-%m-%d")}
        if self.locations:
            p["loc_mcd"] = ",".join(self.locations)
        if self.job_types:
            p["job_type"] = ",".join(self.job_types)
        return {k: v for k, v in p.items() if v != ""}

    def fetch(self, limit: int, skip=lambda job_id: False) -> list[Job]:
        jobs: dict[str, Job] = {}
        for kw in self.keywords:
            self.log(m("saramin_search", kw=kw))
            try:
                data = get_json(f"{endpoint('SARAMIN', ENDPOINT)}?{urlencode(self._params(kw))}")
            except HTTPStatusError as e:
                raise AdapterError(m("e_saramin_http", status=e.status)) from e
            finally:
                polite_sleep(*self.delay)
            if "code" in data and "jobs" not in data:
                raise AdapterError(m("e_saramin_api", detail=ERRORS.get(int(data["code"]), data.get("message"))))
            for j in (data.get("jobs") or {}).get("job") or []:
                job = parse_job(j)
                if job.status == "open" and job.job_id not in jobs and not skip(job.job_id):
                    jobs[job.job_id] = job
        return list(jobs.values())[:limit]
