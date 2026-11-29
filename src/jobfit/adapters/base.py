from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date

_DATE_RE = re.compile(r"(\d{4})\s*[-./年]\s*(\d{1,2})\s*[-./月]\s*(\d{1,2})")


def normalize_date(value) -> str | None:
    """마감일 문자열 → YYYY-MM-DD. '2026.12.31 (금) 23:59', '2026/12/31', '2026年12月31日', ISO 시각 포함 허용.
    날짜로 읽을 수 없으면(상시·ASAP·잘못된 날짜) None."""
    m = _DATE_RE.search(str(value or ""))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError:
        return None


@dataclass
class Job:
    site: str
    job_id: str
    company: str
    position: str
    url: str
    due: str | None = None          # YYYY-MM-DD, None = 상시채용
    location: str = ""
    years_from: int | None = None
    years_to: int | None = None
    employment_type: str = ""
    remote: bool = False
    status: str = ""
    sections: dict = field(default_factory=dict)   # 주요업무/자격요건/우대사항 등 원문
    apply_type: str = "unknown"     # platform | company_site | unknown
    apply_url: str = ""             # 회사 채용 사이트 등 외부 지원 링크(알려진 경우)
    country: str = "kr"             # kr | us | ca | au | jp

    def __post_init__(self):
        self.due = normalize_date(self.due) if self.due else None

    def text(self, limit: int = 6000) -> str:
        body = "\n\n".join(f"[{k}]\n{v}" for k, v in self.sections.items() if v)
        return body[:limit]

    def to_dict(self) -> dict:
        return asdict(self)


class AdapterError(RuntimeError):
    pass
