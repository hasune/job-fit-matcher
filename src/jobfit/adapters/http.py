"""정직하게 신원을 밝히는 소량 HTTP GET. UA 위장·우회 없음."""
from __future__ import annotations

import json
import os
import random
import time
import urllib.error
import urllib.request

from .. import __version__

USER_AGENT = f"job-fit-matcher/{__version__} (personal use; +https://github.com/hasune/job-fit-matcher)"


def endpoint(name: str, default: str) -> str:
    """외부 API 기준 주소. 기본은 실제 서비스이고, E2E 테스트에서만 JOBFIT_<NAME>_BASE 로 목 서버를 가리킨다."""
    return (os.environ.get(f"JOBFIT_{name}_BASE") or default).rstrip("/")


def get(url: str, *, accept: str = "text/html", timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept,
                                               "Accept-Language": "ko-KR,ko;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise HTTPStatusError(e.code, url) from e


def get_json(url: str, **kw) -> dict:
    return json.loads(get(url, accept="application/json", **kw))


def polite_sleep(lo: float, hi: float):
    time.sleep(random.uniform(lo, hi))


class HTTPStatusError(RuntimeError):
    def __init__(self, status: int, url: str):
        super().__init__(f"HTTP {status}")
        self.status = status
        self.url = url
