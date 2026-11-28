"""원티드 어댑터 (비로그인, robots.txt 준수).

robots.txt 에서 /api/, /search 는 Disallow 이므로 직접 호출하지 않는다.
허용 경로만 방문한다:
  - 직무 목록  /wdlist/{직군}/{직무}  : Playwright로 렌더링 후 카드 링크 수집
  - 공고 상세  /wd/{id}               : SSR된 __NEXT_DATA__ 파싱
"""
from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path
from typing import Iterable
from urllib.parse import urlencode

from .base import AdapterError, Job

BASE = "https://www.wanted.co.kr"
CATEGORIES = json.loads((Path(__file__).with_name("wanted_categories.json")).read_text("utf-8"))
SECTION_KEYS = [("intro", "소개"), ("main_tasks", "주요업무"), ("requirements", "자격요건"),
                ("preferred_points", "우대사항"), ("benefits", "혜택 및 복지"),
                ("hire_rounds", "채용 전형")]


def resolve_category(name_or_id) -> tuple[int, int]:
    """'DevOps / 시스템 관리자' 또는 674 → (직군 id, 직무 id)."""
    key = str(name_or_id).strip()
    for c in CATEGORIES:
        for j in c["jobs"]:
            if key == str(j["id"]) or key.replace(" ", "") == j["title"].replace(" ", ""):
                return c["id"], j["id"]
    raise ValueError(f"원티드 직무 카테고리를 찾을 수 없음: {name_or_id}")


def list_url(cat: int, job: int, years: int = -1, locations: Iterable[str] = ("all",)) -> str:
    q = [("country", "kr"), ("job_sort", "job.latest_order"), ("years", years)]
    q += [("locations", loc) for loc in locations]
    return f"{BASE}/wdlist/{cat}/{job}?{urlencode(q)}"


def parse_detail(job_id: str, html: str) -> Job:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise AdapterError(f"wd/{job_id}: __NEXT_DATA__ 없음 (페이지 구조 변경?)")
    data = json.loads(m.group(1))["props"]["pageProps"].get("initialData") or {}
    if not data.get("position"):
        raise AdapterError(f"wd/{job_id}: initialData.position 없음")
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
    )


class WantedAdapter:
    site = "wanted"

    def __init__(self, *, delay=(3.0, 7.0), headless: bool = True, log=print):
        self.delay = delay
        self.headless = headless
        self.log = log
        self._pw = self._browser = self._page = None

    # --- lifecycle ---
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=self.headless)
        ctx = self._browser.new_context(locale="ko-KR", viewport={"width": 1280, "height": 900})
        self._page = ctx.new_page()
        return self

    def __exit__(self, *exc):
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()

    def _sleep(self):
        time.sleep(random.uniform(*self.delay))

    # --- 목록 ---
    def list_job_ids(self, category, *, years: int = -1, locations=("all",), limit: int = 40) -> list[str]:
        cat, job = resolve_category(category)
        url = list_url(cat, job, years, locations)
        self.log(f"  목록: {url}")
        page = self._page
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        try:
            page.wait_for_selector('a[href^="/wd/"]', timeout=15000)
        except Exception as e:
            raise AdapterError(f"목록 카드 셀렉터 실패: {category}") from e
        ids: list[str] = []
        for _ in range(4):  # 소량만: 최대 몇 번 스크롤
            hrefs = page.eval_on_selector_all('a[href^="/wd/"]', "els => els.map(e => e.getAttribute('href'))")
            for h in hrefs:
                m = re.match(r"^/wd/(\d+)", h or "")
                if m and m.group(1) not in ids:
                    ids.append(m.group(1))
            if len(ids) >= limit:
                break
            page.mouse.wheel(0, 2500)
            time.sleep(random.uniform(1.5, 3.0))
        self._sleep()
        return ids[:limit]

    # --- 상세 ---
    def fetch_detail(self, job_id: str) -> Job:
        page = self._page
        resp = page.goto(f"{BASE}/wd/{job_id}", wait_until="domcontentloaded", timeout=30000)
        if resp and resp.status >= 400:
            raise AdapterError(f"wd/{job_id}: HTTP {resp.status}")
        html = page.content()
        self._sleep()
        return parse_detail(job_id, html)
