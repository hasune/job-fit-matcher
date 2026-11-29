# 설계안 — v0.1 (비로그인 · 원티드 · 메일 · 수동 실행)

## 범위
- 포함: 문서 → 프로필 추출(사용자 확인), 원티드 공개 목록/상세 수집, Claude 적합도 평가, 임계값 이상 메일 발송, SQLite 기록
- 제외(이후 마일스톤): 잡코리아·사람인, 로그인 모드, 슬랙·디스코드, 배치 등록, 자가 복구 셀렉터

## 디렉토리 구조
```
.claude/skills/job-fit-matcher/SKILL.md   # Claude Code 스킬 (대화형 진입점)
src/jobfit/
  cli.py            # `jobfit profile | run | test-mail` 진입점
  config.py         # .env / preferences.yaml 로드, 기본값
  documents.py      # PDF·DOCX·MD → 텍스트
  claude.py         # `claude -p` 서브프로세스 래퍼 (JSON 스키마 강제)
  profile.py        # 프로필 추출 → profile.yaml
  adapters/
    base.py         # Job 데이터클래스, Adapter 인터페이스
    saramin.py      # 사람인 오픈 API
    wanted.py       # 원티드 링크 입력 + 상세 GET
  scoring.py        # 공고별 적합도 평가
  notify/email.py   # SMTP 메일 발송 (텍스트 + HTML)
  store.py          # SQLite (data/jobfit.db)
inputs/             # 사용자 이력서 등 (gitignore)
data/               # DB·로그 (gitignore)
preferences.example.yaml, .env.example
```

## 스킬(SKILL.md) 형태
- frontmatter `name`, `description`(트리거: "채용 공고 매칭", "공고 찾아줘" 등)
- 본문은 절차서: ① 입력 문서 경로 확인(없으면 사용자에게 질문) → ② `uv run jobfit profile` 실행 후 profile.yaml을 요약해 사용자 확인·수정 → ③ preferences.yaml 확인 → ④ `uv run jobfit run` 실행 → ⑤ 결과 요약 보고.
- 무거운 작업(수집·평가·메일)은 전부 CLI가 수행 → 스킬은 오케스트레이션만. 나중에 배치(launchd/cron)에서도 같은 CLI를 그대로 사용.

## 배치 실행 시 Claude 호출 방식
- `claude -p --output-format json --json-schema <schema> --tools "" --model <JOBFIT_MODEL>` 를 subprocess로 호출, 프롬프트는 stdin.
  - 도구 비활성화(`--tools ""`)로 공고 본문의 프롬프트 인젝션이 도구 실행으로 이어지지 않게 함.
  - 결과는 `structured_output` 필드(JSON 스키마 검증)에서 읽음.
- 사용자의 Claude Code 로그인/구독을 그대로 사용 → 별도 API 키 불필요. (원하면 `ANTHROPIC_API_KEY` 환경변수로도 동작)
- 공고 1건 = 호출 1회. 이미 점수가 있는 공고는 재평가하지 않음(비용 절감).
- 평가 전 로컬 사전 필터(제외 키워드/기업, 연차 범위, 제목 키워드)로 호출 수를 줄임.

## 원티드 수집 방식 (robots.txt 준수)
- robots.txt: `/api/`, `/search` Disallow → **검색 페이지와 API를 직접 호출하지 않음.**
- 허용 경로만 방문: 직군 목록 `/wdlist/{직군}/{직무}` (Playwright로 렌더링, 스크롤로 소량 로드) → 상세 `/wd/{id}` (`__NEXT_DATA__`의 SSR 데이터 파싱).
- 키워드 검색 대신: 프로필에서 직군/직무 카테고리 + 제목 키워드를 생성하고 목록을 로컬에서 필터.
- 요청 간 랜덤 지연(기본 3–7초), 실행당 상세 최대 `MAX_DETAILS`(기본 20), 하루 실행 `MAX_RUNS_PER_DAY`(기본 2). IP 변경·캡차 우회 없음.

## 메일 발송
- 표준 라이브러리 `smtplib` + STARTTLS(587) / SSL(465). `.env`: `SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, NOTIFY_EMAIL`.
- Gmail은 앱 비밀번호 사용. 비밀번호는 로그에 남기지 않음.
- 본문: 스펙 §9 형식(점수, 회사—포지션, 마감, 핏 3줄, 우려 1줄, 링크), 마감 3일 이내 강조, 사이트 실패 시 실패 표시. `--dry-run`은 발송 없이 콘솔 출력.

## 저장 (SQLite)
- `jobs`(site, job_id, company, position, due, url, raw_json, first_seen)
- `scores`(site, job_id, score, breakdown_json, reasons, concern, scored_at)
- `sent`(site, job_id, sent_at) — 이전 발송 공고 제외
- `runs`(started_at, status, stats_json) — 하루 실행 횟수 제한

## 변경 (구현 중 확인 결과 반영, 2026-11-29)
- **원티드 자동 탐색 제외**: CloudFront가 HeadlessChrome UA를 403으로 차단하고, 목록은 robots 금지 경로(`/api/`)로 렌더링되며, sitemap도 403. 약관 제19조 7항(기술적 조치 무력화 금지)과 충돌하므로 Playwright 탐색을 제거했다. → 사용자가 `inputs/wanted_urls.txt` 에 링크를 넣고, `/wd/{id}` 상세만 신원을 밝힌 UA로 소량 GET 한다.
- **v0.1 자동 수집 사이트 = 사람인 공식 오픈 API** (사용자 결정). 본문이 없는 메타데이터로 평가한다.
- Playwright 의존성 제거(v0.1에서는 불필요). 잡코리아 도입 시(v0.2) 정책 확인 후 재검토.
- 사이트는 `preferences.yaml` 의 `sites:` 에서 골라 쓰며 하나 이상 필요. 희망 조건(기업 규모·최소 연봉 등)은 데이터가 있으면 하드 필터, 없으면 평가 프롬프트에 반영.
- 공고 원문 스냅샷을 SQLite에 보관(공고가 내려가도 로컬에서 확인 가능).

## 추가 (사용자 요청 반영, 2026-11-29)
- **아침 브리핑**: 실행마다 신규가 없어도 다이제스트 발송. 섹션 = 마감 임박(D-3, 과거 발송분 리마인더) / 오늘의 추천 / 상시채용. 모든 공고에 D-day.
- **회사 채용 사이트 교차 확인**(`verify.py`): 임계값 이상 공고만, `claude -p --tools WebSearch,WebFetch --allowedTools WebSearch,WebFetch --permission-mode dontAsk` 로 빈 임시 디렉터리에서 실행. 결과(지원 경로, 회사 공고 URL, 진행 여부, 마감일, 불일치)를 SQLite에 20시간 캐시. 회사 기준 마감이면 브리핑에서 제외.
- **스케줄**(`schedule.py`): v0.2 항목을 앞당김. macOS launchd(로그인 셸로 PATH·Claude 인증 유지), Linux cron/Windows schtasks 는 명령 출력.

## 글로벌 확장 (2026-11-29)
- **하나의 스킬 + 국가 팩**: 프로필·평가·교차 확인·브리핑·채널·스케줄은 공통, `countries.py` 에 국가별 검색 출처·단서 플랫폼·ATS 힌트. 국가: kr, us, ca, au, jp.
- **언어**: `notify/i18n.py` 에 ko/en/ja 문구. Claude 출력(핏 이유·우려·요약·확인 메모)도 `language` 로 지시. 평가 캐시는 언어를 구분하지 않음(언어를 바꾸면 이미 평가된 공고는 이전 언어 문구).
- **ATS 공식 API**(`adapters/ats.py`): Greenhouse·Lever·Ashby 공개 공고 API(인증 불필요, 문서화). 검색 결과의 ATS URL, 관심 기업 `ats:` 지정 시 Claude 호출 없이 원문. 보드 전체 중 **직무명** 키워드 일치 + 지역으로 1차 선별.
- **플랫폼 = 단서**: 약관이 불명확한 플랫폼(LinkedIn·Indeed·SEEK·doda 등)은 페이지를 열지 않고 검색 스니펫 → 회사 공식 페이지에서 같은 공고를 찾음. 못 찾으면 스니펫 기반 평가 + "원문 미확인" 표시.
- 해외 공고는 비자 스폰서십(`visa_sponsorship`)·현지 조건(`countries.<code>`)을 평가에 반영.

## 브리핑 디자인 원칙 (2026-11-29)
- 무채색이 기본입니다: 흰 배경, 검정·회색 텍스트, 얇은 구분선. 위계는 글자 크기·굵기·여백으로 만들고 박스 배경색은 쓰지 않습니다.
- 포인트 색은 하나(`ACCENT`)만, 꼭 봐야 할 곳에만 씁니다: 마감 임박(D-3 이내)과 회사 사이트와 내용이 다르다는 경고. 나머지 D-day·상시·점수는 무채색입니다.
- 슬랙·디스코드·텔레그램도 같은 원칙입니다. 이모지·굵게·embed 색은 마감 임박에만 씁니다.
- 메일 클라이언트 제약:
  - table 레이아웃과 인라인 스타일만 씁니다.
  - 버튼에는 `bgcolor` 속성도 같이 넣습니다(Outlook).
  - 다크 모드 자동 반전에 대비해 순백·순흑 대신 거의 흰색·거의 검정을 씁니다.
- 팔레트 회귀 테스트: `tests/test_regressions_e2e.py::test_design_uses_neutral_palette_and_one_accent`

## MCP 연계 로드맵 (설계 메모)
상태는 **미구현**입니다. 로드맵과 설계 메모만 정리했습니다.

**순서**
1. **Gmail MCP로 브리핑 발송**: SMTP·앱 비밀번호 설정을 없앱니다. 가장 큰 진입 장벽을 낮추는 항목입니다.
2. **Google Calendar MCP**: 관심 공고의 마감일을 등록합니다.
3. **Notion / Google Sheets MCP**: 지원 현황표(관심 → 지원 → 면접 → 결과)를 기록합니다.

**원칙**
- **옵트인입니다.**
  - MCP가 없는 사용자도 지금과 똑같이 동작해야 합니다. 메일은 SMTP, 나머지 채널은 웹훅입니다.
  - 스킬이 설치·인터뷰 단계에서 사용자의 MCP 연결 여부를 감지합니다. 연결돼 있으면 "Gmail 연결로 보낼까요?"처럼 제안만 합니다.
  - 켜고 끄는 설정은 `preferences.yaml`에 둡니다(예: `notify.channels: [gmail_mcp]`, `integrations.calendar: true`).
- **도구 경계는 바꾸지 않습니다.**
  - 공고 수집·평가·교차 확인 단계는 지금처럼 동작합니다. 평가는 도구를 모두 끄고, 확인은 WebSearch·WebFetch만 허용합니다.
  - MCP 도구는 이 단계들에 절대 열지 않습니다. 공고 본문의 프롬프트 인젝션이 메일 발송·캘린더·문서 쓰기 권한으로 번지는 것을 막기 위해서입니다.
  - MCP는 **검증이 끝난 결과를 보내거나 기록하는 마지막 단계에서만** 씁니다.
  - 이 단계의 `claude -p` 호출 설계:
    - 입력은 이미 만들어진 브리핑 데이터(구조화 JSON)뿐입니다. 공고 원문은 넣지 않습니다.
    - 허용 도구는 해당 MCP의 특정 도구 하나로 좁힙니다(`--allowedTools mcp__gmail__send_email` 등).
    - 받는 사람·캘린더·문서 ID는 프롬프트가 아니라 사용자 설정에서 고정값으로 넘깁니다.
- **실패해도 안전해야 합니다.** MCP 발송·기록이 실패하면 기존 채널(SMTP·웹훅)로 넘어가거나 실패를 표시합니다. 그날 발송 기록은 실제로 보낸 경우에만 남깁니다(B10과 같은 원칙).
- **멱등성**:
  - 캘린더 일정과 현황표 행은 (site, job_id)를 키로 만들거나 갱신합니다. 재실행·중복 공고(B03 병합)에서 두 번 생기지 않아야 합니다.
  - 마감일이 바뀌면 같은 일정을 수정합니다.

**먼저 확인할 것 (기술 검증)**
- **설정 로딩**: 백그라운드 `claude -p` 실행에서 사용자의 MCP 설정이 잡히는지 확인해야 합니다.
  - 대상은 claude.ai 커넥터, `~/.claude.json`이나 프로젝트 `.mcp.json`의 서버입니다.
  - 지금 `claude.py`는 빈 임시 폴더에서 실행하므로 프로젝트 범위 설정은 잡히지 않습니다.
  - 사용자 범위 설정과 claude.ai 커넥터가 headless·`--permission-mode dontAsk`에서 동작하는지, 인증(OAuth) 만료 시 어떻게 실패하는지 확인해야 합니다.
- **스케줄 실행**: launchd·cron 환경(로그인 셸 PATH만 있음)에서도 MCP 서버를 띄울 수 있는지 확인해야 합니다. 원격 커넥터는 네트워크 인증, 로컬 stdio 서버는 실행 파일 경로가 문제입니다.
- **필요하면 MCP 설정 명시**: `--mcp-config`로 필요한 서버만 명시해 넘기는 방식이 사용자 전체 설정을 상속하는 방식보다 안전한지 비교합니다. 최소 권한, 재현성 측면입니다.
- **E2E 검증**: 가짜 MCP 서버(stdio)를 만들어 위 경계를 테스트합니다.
  - 평가 호출에는 MCP 도구가 없어야 합니다.
  - 발송 호출에는 지정 도구만 있어야 합니다.
  - 받는 사람 고정을 검사합니다.
