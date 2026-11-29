from __future__ import annotations

from dataclasses import asdict, dataclass, field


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

    def text(self, limit: int = 6000) -> str:
        body = "\n\n".join(f"[{k}]\n{v}" for k, v in self.sections.items() if v)
        return body[:limit]

    def to_dict(self) -> dict:
        return asdict(self)


class AdapterError(RuntimeError):
    pass
