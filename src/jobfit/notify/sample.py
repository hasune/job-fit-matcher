"""브리핑 메일 디자인 확인용 가상 데이터 (실존 기업·공고 아님)."""
from __future__ import annotations

from datetime import date, timedelta

from ..adapters.base import Job


def _d(n: int) -> str:
    return (date.today() + timedelta(days=n)).isoformat()


def _s(score, reasons, concern, summary=""):
    return {"score": score, "reasons": reasons, "concern": concern, "summary": summary}


def sample_digest():
    ok = lambda url, dl: {"apply_channel": "company_site", "company_posting_url": url,  # noqa: E731
                          "found_on_company_site": True, "status": "open", "deadline": dl,
                          "mismatches": [], "note": ""}
    hits = [
        {"job": Job("wanted", "1001", "가나다모빌리티", "MLOps 플랫폼 아키텍트", "https://example.com/wd/1001",
                    due=_d(1), location="서울 강남구", apply_type="company_site",
                    apply_url="https://careers.example.com/1001"),
         "score": _s(91, ["MLOps 플랫폼 설계·운영 경험이 핵심 업무와 일치", "쿠버네티스 온프레미스 운영 요구와 부합",
                          "팀 리드 경험이 아키텍트 역할 기대치와 맞음"], "차량 도메인 경험 우대 — 직접 경험 없음",
                     "사내 ML 학습·배포 플랫폼 아키텍처 설계와 표준화. 10년 이상, K8s·MLOps 필수."),
         "verify": ok("https://careers.example.com/1001", _d(1))},
        {"job": Job("wanted", "1002", "라마바테크", "AI Platform Engineering Lead", "https://example.com/wd/1002",
                    due=_d(12), location="경기 성남시", apply_type="platform"),
         "score": _s(86, ["추론 플랫폼 구축 경험과 직결", "Java/Spring 백엔드 리딩 요건 충족",
                          "대기업 계열 · 연봉 상한 높음"], "GPU 클러스터 대규모 운영 근거 부족",
                     "LLM 서빙·학습 인프라 플랫폼 팀 리드. 8년+, 피플 매니징 2년+."),
         "verify": {"apply_channel": "company_site", "company_posting_url": "https://careers.example.com/1002",
                    "found_on_company_site": True, "status": "open", "deadline": _d(5),
                    "mismatches": ["마감일: 플랫폼 " + _d(12)[5:] + ", 회사 사이트 " + _d(5)[5:],
                                   "경력: 플랫폼 8년 이상, 회사 사이트 10년 이상"],
                    "note": "회사 사이트 마감이 더 빠릅니다. 회사 사이트 기준으로 준비하세요."}},
        {"job": Job("company", "1003", "사아자소프트", "백엔드 테크리드 (Java/Spring)", "https://careers.example.com/1003",
                    due=_d(20), location="서울 송파구", apply_type="company_site",
                    apply_url="https://careers.example.com/1003"),
         "score": _s(82, ["Java 21·Spring Batch 대용량 정산 경험이 핵심 업무와 일치",
                          "모듈러 모놀리스 전환 경험이 아키텍처 개선 과제와 맞음"], "핀테크 규제 도메인 경험 없음"),
         "verify": ok("https://careers.example.com/1003", _d(20))},
        {"job": Job("wanted", "1004", "차카타 재팬", "Platform Engineering Manager (일본어)", "https://example.com/wd/1004",
                    due=None, location="서울 중구", apply_type="platform"),
         "score": _s(80, ["일본어 비즈니스 유창 요건 충족", "플랫폼 표준화·개발 생산성 리드 경험과 일치"],
                     "상시채용 — 예고 없이 마감될 수 있음"),
         "verify": None},
        {"job": Job("wanted", "1005", "파하AI", "AI Agent Developer Experience Lead", "https://example.com/wd/1005",
                    due=None, location="경기 판교", apply_type="platform"),
         "score": _s(77, ["AI 에이전트 기반 개발 체계 구축 경험과 직결", "회귀 검증 자동화 경험이 강점"],
                     "스타트업 규모 — 희망 기업 규모와 다름"),
         "verify": {"apply_channel": "platform", "company_posting_url": "", "found_on_company_site": False,
                    "status": "unknown", "deadline": "", "mismatches": [], "note": ""}},
    ]
    reminders = [
        {"job": Job("wanted", "0901", "에이비씨시스템즈", "클라우드 플랫폼 팀장", "https://example.com/wd/901",
                    due=_d(0), location="서울 영등포구", apply_type="platform"),
         "score": _s(84, ["클라우드 플랫폼 운영 리딩 요구와 일치"], "AWS 대규모 운영 경험 확인 필요"),
         "verify": None, "reminder": True},
    ]
    dropped = [{"job": Job("wanted", "0902", "디이에프", "AI 플랫폼 아키텍트", "u"), "reason": "회사 사이트 기준 마감"}]
    failures = ["사람인: SARAMIN_API_KEY 가 .env 에 없습니다"]
    stats = {"fetched": 16, "filtered": 5, "scored": 9, "verified": 4, "threshold": 75}
    return hits, failures, stats, reminders, dropped
