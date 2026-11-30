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
    dropped = [{"job": Job("wanted", "0902", "디이에프", "AI 플랫폼 아키텍트", "u"), "reason": "회사 채용 페이지에서 마감됨"}]
    failures = ["사람인: SARAMIN_API_KEY 가 .env 에 없습니다"]
    stats = {"fetched": 16, "filtered": 5, "scored": 9, "reused": 2, "verified": 4, "threshold": 75}
    return hits, failures, stats, reminders, dropped


# ---- 해외 국가 샘플 (가상 기업: Acme·Globex·Initech 등 대중문화 속 가공 회사명) ----
_TXT = {
    "en": {
        "r1": ["Led an MLOps platform team — matches the core of this role",
               "Kubernetes and model-serving (Triton) experience fits the stack",
               "Platform standardization work maps to the 'paved road' mandate"],
        "c1": "Requires US work authorization — sponsorship not mentioned",
        "s1": "Own the ML platform roadmap: training pipelines, feature store, model serving. 8+ yrs.",
        "r2": ["Backend tech-lead experience with Java/Spring at scale", "Data-migration track record is a plus"],
        "c2": "Fintech compliance domain is new to you",
        "r3": ["AI-agent developer-productivity work aligns with the team's charter"],
        "c3": "Early-stage startup — differs from preferred company size",
        "mm": "Deadline: listing says {a}, company page says {b}", "note": "Apply on the company page; the job board copy is older.",
    },
    "ja": {
        "r1": ["MLOps基盤チームのリード経験が職務の中核と一致", "Kubernetes・推論基盤(Triton)の経験が技術要件に合致",
               "開発標準化の実績が求める役割と重なる"],
        "c1": "日本語ビジネスレベル必須 — 要件は満たすが面接は日本語",
        "s1": "ML基盤のロードマップを担当。学習パイプライン、特徴量ストア、推論基盤。経験8年以上。",
        "r2": ["Java/Springでの大規模バックエンド設計・リード経験", "データ移行の実績が評価ポイント"],
        "c2": "金融ドメインの経験がない",
        "r3": ["AIエージェントによる開発生産性向上の取り組みと一致"],
        "c3": "スタートアップ — 希望の企業規模と異なる",
        "mm": "締切: 掲載元 {a}、企業ページ {b}", "note": "企業の採用ページから応募してください。",
    },
}
_TXT["ko"] = {
    "r1": ["MLOps 플랫폼 팀 리드 경험이 핵심 업무와 일치", "쿠버네티스·추론 플랫폼(Triton) 경험이 기술 요건과 부합",
           "개발 표준화 경험이 역할 기대치와 맞음"],
    "c1": "현지 취업 자격 필요 — 비자 스폰서 여부 언급 없음",
    "s1": "ML 플랫폼 로드맵 총괄: 학습 파이프라인·피처 스토어·모델 서빙. 8년 이상.",
    "r2": ["대규모 Java/Spring 백엔드 테크리드 경험", "데이터 이관 경험이 강점"],
    "c2": "핀테크 규제 도메인 경험 없음",
    "r3": ["AI 에이전트 기반 개발 생산성 경험과 일치"],
    "c3": "초기 스타트업 — 희망 기업 규모와 다름",
    "mm": "마감일: 플랫폼 {a}, 회사 페이지 {b}", "note": "회사 채용 페이지에서 지원하세요.",
}
_PLACES = {
    "us": [("Acme Cloud", "Seattle, WA"), ("Globex AI", "San Francisco, CA (Hybrid)"), ("Initech Data", "Remote (US)"),
           ("Umbrella Labs", "Austin, TX")],
    "ca": [("Acme Cloud Canada", "Toronto, ON"), ("Globex AI", "Vancouver, BC (Hybrid)"),
           ("Initech Data", "Remote (Canada)"), ("Umbrella Labs", "Montréal, QC")],
    "au": [("Acme Cloud", "Sydney NSW"), ("Globex AI", "Melbourne VIC (Hybrid)"), ("Initech Data", "Remote (AU)"),
           ("Umbrella Labs", "Brisbane QLD")],
    "jp": [("サンプルクラウド株式会社", "東京都港区"), ("例示AIテクノロジーズ", "東京都渋谷区 (ハイブリッド)"),
           ("テスト・データ合同会社", "フルリモート"), ("見本ラボ株式会社", "大阪府大阪市")],
}
_ROLES = {
    "jp": ["MLOps基盤アーキテクト", "テックリード（バックエンド）", "AIエージェント開発生産性リード", "プラットフォームエンジニアリングマネージャー"],
    "default": ["Staff ML Platform Engineer", "Backend Tech Lead (Java)", "AI Developer Productivity Lead",
                "Engineering Manager, Platform"],
}


def sample_global(country: str, lang: str):
    """해외 국가용 가상 브리핑 데이터 (lang 은 Claude 출력 문구 언어)."""
    tx = _TXT.get(lang, _TXT["en"])
    places, roles = _PLACES[country], _ROLES.get(country, _ROLES["default"])
    site = {"jp": "company", "us": "greenhouse", "ca": "lever", "au": "ashby"}[country]
    mk = lambda i, due, apply_type="company_site": Job(  # noqa: E731
        site if i != 3 else "lead", f"s{i}", places[i][0], roles[i], f"https://careers.example.com/{country}/{i}",
        due=due, location=places[i][1], apply_type=apply_type, country=country,
        apply_url=f"https://careers.example.com/{country}/{i}" if apply_type == "company_site" else "")
    ok = lambda i, dl: {"apply_channel": "company_site", "company_posting_url": f"https://careers.example.com/{country}/{i}",  # noqa: E731
                        "found_on_company_site": True, "status": "open", "deadline": dl, "mismatches": [], "note": ""}
    hits = [
        {"job": mk(0, _d(2)), "score": _s(92, tx["r1"], tx["c1"], tx["s1"]), "verify": ok(0, _d(2))},
        {"job": mk(1, _d(14)), "score": _s(84, tx["r2"], tx["c2"]),
         "verify": {**ok(1, _d(6)), "mismatches": [tx["mm"].format(a=_d(14)[5:], b=_d(6)[5:])], "note": tx["note"]}},
        {"job": mk(2, None), "score": _s(78, tx["r3"], tx["c3"]), "verify": ok(2, "")},
        {"job": mk(3, None, "platform"), "score": _s(76, tx["r2"][:1], tx["c1"]),
         "verify": {"apply_channel": "platform", "company_posting_url": "", "found_on_company_site": False,
                    "status": "unknown", "deadline": "", "mismatches": [], "note": ""}},
    ]
    stats = {"fetched": 24, "filtered": 7, "scored": 11, "reused": 6, "verified": 3, "threshold": 75}
    return hits, [], stats, [], []
