# job-fit-matcher

이력서·경력기술서·자기소개서와 희망 조건(기업 규모, 연봉, 연차 등)을 기준으로 채용 공고의 **커리어 적합도**를 Claude가 평가합니다. 플랫폼 공고를 **회사 채용 사이트에서 직접 교차 확인**한 뒤 **매일 아침 브리핑 메일**(D-day, 지원 경로 포함)로 보내 주는 개인용 Claude Code 스킬입니다. 서비스가 아니라 각자 자기 PC에서 돌리는 도구입니다.

> 계기: 마음에 둔 공고를 "내일 써야지" 하다가 다음 날 내려가 버린 경험. 그래서 새 공고를 빨리 받아 보고, 본 공고의 원문은 로컬에 남겨 둡니다.

## v0.1 상태
| 항목 | 상태 |
|---|---|
| 사람인 | ✅ 공식 오픈 API (키 필요) |
| 웹 검색 탐색 | ✅ 키 불필요. Claude 웹 검색 → 원티드 공고·회사 공식 채용 페이지 |
| 원티드 | ✅ 웹 검색으로 찾은 공고 + 직접 넣은 링크 (사이트 자체 검색은 사용 안 함) |
| 잡코리아 | ⏳ v0.2 |
| 알림 | ✅ 메일 (SMTP) / 슬랙·디스코드 v0.3 |
| 아침 브리핑 | ✅ 마감 임박(D-3)·오늘의 추천·상시채용, 모든 공고 D-day |
| 회사 사이트 교차 확인 | ✅ 진행 여부·마감일·불일치·지원 경로 |
| 실행 | 수동 `jobfit run` / 매일 자동 `jobfit schedule install` (macOS launchd, Linux cron, Windows schtasks) |
| 로그인 모드 | ⏳ v0.3 |

## 요구 사항
- [Claude Code](https://claude.com/claude-code) (로그인된 `claude` CLI — 평가에 `claude -p` 사용, 별도 API 키 불필요)
- [uv](https://docs.astral.sh/uv/), Python 3.10+

## 빠른 시작
```bash
git clone <this repo> && cd job-fit-matcher
uv sync
cp .env.example .env                     # 메일·사람인 키 입력
cp preferences.example.yaml preferences.yaml
mkdir -p inputs && cp ~/Documents/이력서.pdf inputs/   # 개인 문서 (커밋되지 않음)

uv run jobfit doctor          # 설정 점검
uv run jobfit profile         # inputs/ → profile.yaml (확인 후 수정)
uv run jobfit test-mail       # SMTP 확인
uv run jobfit run --dry-run   # 메일 대신 콘솔 미리보기
uv run jobfit run             # 실제 발송
uv run jobfit schedule install --time 08:00   # 매일 아침 8시 자동 실행
```
또는 Claude Code에서 이 리포를 열고 "나한테 맞는 채용 공고 찾아줘"라고 하면 스킬(`.claude/skills/job-fit-matcher`)이 문서 경로·희망 조건을 물어 가며 위 과정을 진행합니다. 다른 폴더에서도 쓰려면 이 디렉터리를 `~/.claude/skills/` 에 복사하세요.

## 동작
1. **프로필 추출** — 문서(PDF/DOCX/MD)에서 연차·역량·스택·도메인·리드 경험·희망 방향·검색 키워드 추출 → `profile.yaml` (사용자 확인)
2. **수집** — 켜 둔 사이트만. 요청 간 랜덤 지연, 실행당 공고 수·하루 실행 횟수 제한
3. **하드 필터** — 마감·제외 키워드/기업·연차·근무형태·명시 연봉 미달 제외 (Claude 호출 절약)
4. **평가** — 공고마다 `claude -p --json-schema … --tools ""` 로 0~100점 (기술 스택 30, 도메인 20, 레벨 20, 확장성 15, 희망 조건 15) + 핏 이유 3줄·우려 1줄
5. **회사 사이트 교차 확인** — 임계값 이상 공고만. Claude가 회사 공식 채용 페이지(자체 사이트, 그리팅·나인하이어 등)에서 같은 공고를 찾아 진행 여부·마감일·직무/요건 차이를 확인하고, 지원을 어디서 하는지 정리. 회사 기준 마감이면 제외. 검색·페이지 읽기 도구(WebSearch/WebFetch)만 켜고 로그인·지원·폼 제출은 하지 않음. 공고당 약 1분 소요
6. **아침 브리핑** — 신규가 없어도 매일 발송. ⏰ 마감 임박(D-3, 이전에 보낸 공고 리마인더 포함) → ⭐ 오늘의 추천 → ♾ 상시채용(예고 없이 내려갈 수 있음). 공고마다 D-day, 점수, 핏 이유 3줄, 우려 1줄, 지원 경로 링크, 교차 확인 결과. 실패한 사이트 표시
7. **기록** — `data/jobfit.db`(SQLite)에 공고 원문 스냅샷·점수·발송 여부. 이미 보낸 공고는 다시 보내지 않고, 이미 평가한 공고는 재평가하지 않음

## 개인정보·보안
- `.env`(SMTP 비밀번호·API 키), `inputs/`(이력서 등), `profile.yaml`, `preferences.yaml`, `data/` 는 `.gitignore` 에 포함되어 커밋되지 않습니다.
- 비밀 값은 로그·알림에 출력하지 않습니다.
- 이력서·공고 내용은 평가를 위해 사용자의 Claude 계정으로 전송됩니다.
- 평가 호출은 도구를 끈 상태(`--tools ""`)로 실행되어, 공고 본문에 숨은 지시문이 있어도 명령 실행으로 이어지지 않습니다.

## 사이트 이용 정책 (2026-11 확인) — 반드시 읽어 주세요
**각 사이트 이용약관·robots.txt 준수 책임은 사용자에게 있습니다.** 이 도구는 개인 열람 목적의 소량 수집만을 위해 만들어졌고, 수집 데이터를 재배포·공유·상업적으로 이용하는 기능은 없으며 그렇게 써서도 안 됩니다. 정책은 바뀔 수 있으니 사용 전 직접 다시 확인하세요.

### 원티드 (wanted.co.kr)
- **robots.txt**: `/api/`, `/search`, `/company-list`, `/profile/`, `/my/` 등 Disallow. 공고 상세 `/wd/{id}` 와 직무 목록 `/wdlist` 는 허용. `sitemap.xml` 은 비브라우저 요청에 403.
- **기술적 차단**: CloudFront가 `HeadlessChrome` User-Agent를 403으로 차단합니다(목록 페이지는 내부적으로 금지 경로인 `/api/` 를 호출해 렌더링).
- **개인회원 이용약관(2026.08.06 본)**
  - 제19조 7항: 사전 허락 없이 자동화 수단(매크로, 봇, 스파이더, 스크래퍼 등)으로 게시물 등을 수집하거나 회사의 기술적 조치를 무력화(IP 변경, 캡차 우회 등)하는 행위 금지
  - 제19조 2항: 서비스로 얻은 정보를 사전 동의 없이 상업적으로 사용하거나 제3자에게 제공 금지
- **이 도구의 대응**: 헤드리스 자동 탐색을 하지 않고, UA 위장 같은 우회도 하지 않습니다. 사용자가 직접 본 공고 링크(`inputs/wanted_urls.txt`)의 상세 페이지만 신원을 밝힌 UA(`job-fit-matcher/…`)로 3~7초 간격, 실행당 최대 20건 요청합니다. 403을 받으면 즉시 중단합니다. 이것도 약관상 회색지대일 수 있으므로 불안하면 `sites.wanted: false` 로 두세요.

### 웹 검색 탐색 (`sites.websearch`)
- 채용 플랫폼의 내부 검색·API 대신 **검색엔진 결과**(Claude WebSearch)로 공고 URL을 찾습니다.
- 원티드 `/wd/{id}` → 위 원티드 방식으로 상세 GET. 회사 공식 채용 페이지(자체 사이트, 그리팅·나인하이어 등) → Claude가 해당 페이지 1건을 읽어 정리.
- 사람인·잡코리아·링크드인 등 다른 플랫폼 페이지는 약관 확인 전이라 건너뜁니다.
- 검색엔진 색인 시차가 있어 "오늘 올라온 공고"를 놓칠 수 있습니다. 사람인 API 같은 공식 소스와 함께 쓰는 걸 권장합니다.

### 사람인 (saramin.co.kr)
- [사람인 오픈 API](https://oapi.saramin.co.kr)의 채용공고 검색만 사용합니다. 공고 상세 페이지는 수집하지 않습니다(평가는 제목·키워드·직무·경력·연봉 등 메타데이터 기준).
- API 이용 주의사항: access-key 타인 공유 금지, API를 이용한 유료 서비스·재판매 금지, 파생 제품 생성 금지 등. 문서상 하루 최대 500회 호출. 이 도구는 실행당 키워드 수(최대 8회)만큼 호출합니다.
- robots.txt: 공고 검색 API와 무관. GPTBot 등 AI 학습 크롤러는 차단돼 있습니다.

### 잡코리아 (jobkorea.co.kr)
- v0.2에서 지원 예정. 이용 방식은 약관·robots.txt 확인 후 결정합니다.

## 설정
- `.env` — `.env.example` 참고 (SMTP, `SARAMIN_API_KEY`, `FIT_THRESHOLD`, `JOBFIT_MODEL`, 수집 제한)
- `preferences.yaml` — `preferences.example.yaml` 참고 (사이트 선택, 키워드, 지역, 연차, 최소 연봉, 기업 규모, 제외 목록)

## 개발
```bash
uv run pytest
```
설계: [docs/DESIGN.md](docs/DESIGN.md) · 스펙: [SPEC.md](SPEC.md)

## 라이선스
MIT
