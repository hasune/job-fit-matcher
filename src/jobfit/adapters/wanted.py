"""원티드 어댑터 — 링크 입력 방식 (비로그인).

확인 결과(2026-11):
- robots.txt: /api/, /search 등 Disallow, /wd/{id} 상세는 허용.
- CloudFront가 HeadlessChrome UA를 403으로 차단 → 헤드리스 자동 탐색은 사이트의 기술적 조치에
  해당하며 이용약관 제19조 7항(기술적 조치 무력화 금지)과 충돌하므로 하지 않는다.
따라서 공고 '발견'은 사용자가 링크를 inputs/wanted_urls.txt 에 넣고,
상세 수집만 정직한 UA의 소량 GET으로 수행한다.
"""
from __future__ import annotations

from ..messages import m

import json
import re
from pathlib import Path

from .base import AdapterError, Job
from .http import HTTPStatusError, endpoint, get, polite_sleep

BASE = "https://www.wanted.co.kr"
SECTION_KEYS = [("intro", "소개"), ("main_tasks", "주요업무"), ("requirements", "자격요건"),
                ("preferred_points", "우대사항"), ("benefits", "혜택 및 복지"),
                ("hire_rounds", "채용 전형")]
ID_RE = re.compile(r"wanted\.co\.kr/wd/(\d+)|^\s*(\d{4,})\s*$")


def read_ids(path: Path) -> list[str]:
    """URL 또는 숫자 id 를 한 줄에 하나씩. # 주석 허용."""
    if not path.exists():
        return []
    ids: list[str] = []
    for line in path.read_text("utf-8").splitlines():
        line = line.split("#")[0]
        for m in ID_RE.finditer(line):
            i = m.group(1) or m.group(2)
            if i not in ids:
                ids.append(i)
    return ids


def parse_detail(job_id: str, html: str) -> Job:
    found = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not found:
        raise AdapterError(m("e_wanted_struct", id=job_id, what="__NEXT_DATA__"))
    try:
        data = json.loads(found.group(1))["props"]["pageProps"].get("initialData") or {}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise AdapterError(m("e_wanted_struct", id=job_id, what="__NEXT_DATA__ JSON")) from e
    if not data.get("position"):
        raise AdapterError(m("e_wanted_struct", id=job_id, what="initialData.position"))
    addr = data.get("address") or {}
    career = data.get("career") or {}
    return Job(
        site="wanted",
        job_id=str(job_id),
        company=(data.get("company") or {}).get("company_name", ""),
        position=data["position"],
        url=f"{BASE}/wd/{job_id}",
        due=data.get("due_time"),
        location=" ".join(x for x in (addr.get("location"), addr.get("district")) if x),
        years_from=career.get("annual_from"),
        years_to=career.get("annual_to"),
        employment_type=data.get("employment_type") or "",
        remote=bool(data.get("is_remote_work")),
        status=data.get("status") or "",
        sections={label: (data.get(k) or "").replace("​", "").strip()
                  for k, label in SECTION_KEYS},
        # out_link 가 있으면 회사 채용 사이트에서 지원하는 공고
        apply_type="company_site" if data.get("out_link") else "platform",
        apply_url=data.get("out_link") or "",
    )


class WantedAdapter:
    site = "wanted"

    def __init__(self, ids: list[str], *, delay=(3.0, 7.0), log=print):
        self.ids = ids
        self.delay = delay
        self.log = log
        self.problems: list[str] = []  # 실패했지만 계속 진행한 항목 → 브리핑 하단에 표시

    def fetch(self, limit: int, skip=lambda job_id: False) -> list[Job]:
        jobs: list[Job] = []
        for job_id in self.ids:
            if len(jobs) >= limit:
                break
            if skip(job_id):
                continue
            try:
                html = get(f"{endpoint('WANTED', BASE)}/wd/{job_id}")
                jobs.append(parse_detail(job_id, html))
            except HTTPStatusError as e:
                if e.status == 403:
                    raise AdapterError(m("e_wanted_403")) from e
                self.log(m("wanted_http", id=job_id, status=e.status))
            except (AdapterError, OSError) as e:  # 공고 하나(구조 변경·타임아웃)가 나머지를 막지 않게
                self.log(f"  {e}")
                self.problems.append(f"wanted/{job_id}: {e}")
            finally:
                polite_sleep(*self.delay)
        return jobs
