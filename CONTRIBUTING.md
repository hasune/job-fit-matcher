# 기여 가이드

관심 가져 주셔서 고마워요! 버그 제보, 문서 개선, 새 채용 소스·알림 채널 모두 환영합니다.

## 개발 환경
```bash
git clone https://github.com/hasune/job-fit-matcher && cd job-fit-matcher
uv sync
uv run pytest
uv run jobfit preview-mail        # 가상 데이터로 브리핑 디자인 확인 → data/sample_digest.html
```
실제 수집·평가를 돌려 보려면 README의 빠른 시작을 따르세요. `--dry-run` 이면 알림을 보내지 않습니다.

## 구조
```
src/jobfit/
  adapters/      채용 소스 (saramin: 공식 API, wanted: 상세 GET, websearch: 검색엔진 기반 탐색)
  filters.py     평가 전 하드 필터
  scoring.py     claude -p 적합도 평가 (도구 비활성화)
  verify.py      회사 채용 사이트 교차 확인 (WebSearch/WebFetch 만 허용)
  notify/        digest.py(공통 데이터) → email·slack·discord·telegram 렌더러
  pipeline.py    수집 → 필터 → 평가 → 확인 → 알림 → 기록
  schedule.py    launchd / cron / schtasks
.claude/skills/job-fit-matcher/SKILL.md   대화형 진입점
```

## 새 채용 소스(어댑터) 추가 원칙
이 프로젝트가 계속 공개될 수 있으려면 아래를 꼭 지켜 주세요.
1. **공식 API 우선.** 없으면 robots.txt 가 허용하는 경로만, 신원을 밝힌 User-Agent로, 소량·랜덤 지연.
2. **차단 우회 금지.** UA 위장, 헤드리스 탐지 회피, IP 변경, 캡차 우회, 로그인 우회는 받지 않습니다.
3. PR 설명에 확인한 robots.txt·이용약관 조항과 확인 날짜를 적어 주세요. README의 "사이트 이용 정책"에도 반영합니다.
4. 어댑터는 `fetch(limit, skip) -> list[Job]` 를 구현하고, 실패는 `AdapterError` 로 올립니다(다른 사이트 결과는 계속 발송됨).

## 새 알림 채널 추가
`notify/digest.py` 의 `build_digest()` 결과(dict)를 받아 렌더링·전송하는 함수를 `notify/` 에 추가하고, `notify/__init__.py` 의 `CHANNELS`·`dispatch` 에 연결하세요. 메신저의 길이·개수 제한 테스트를 함께 넣어 주세요.

## 테스트 데이터
실존 기업의 실제 공고 원문이나 개인 이력서를 테스트·스크린샷에 넣지 마세요. `notify/sample.py` 처럼 가상 데이터를 씁니다.
