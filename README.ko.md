<div align="center">

# 🎯 job-fit-matcher

[English](README.md) · **한국어** · [日本語](README.ja.md)

**내 이력서를 읽고, 나한테 맞는 채용 공고만 골라, 매일 아침 원하는 채널·언어로 보내 주는 Claude Code 스킬**

🇰🇷 한국 · 🇺🇸 미국 · 🇨🇦 캐나다 · 🇦🇺 호주 · 🇯🇵 일본 — 브리핑은 한국어 · English · 日本語

[![CI](https://github.com/hasune/job-fit-matcher/actions/workflows/ci.yml/badge.svg)](https://github.com/hasune/job-fit-matcher/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-d97757)

<img src="docs/images/briefing-scroll.gif" width="560" alt="아침 채용 브리핑 메일 (가상 데이터)">

</div>

> "내일 써야지" 했던 공고가 다음 날 사라져 있던 적, 있으신가요?
> 이 스킬은 그 아쉬움에서 시작했습니다. 새 공고는 빨리, 마감은 D-day로, 플랫폼과 회사 채용 사이트가 다르면 경고까지.

## ✨ 무엇을 해 주나요

| | |
|---|---|
| 🧠 **커리어 관점 평가** | 키워드 매칭이 아니라 Claude가 기술 스택·도메인·레벨·커리어 확장성·희망 조건으로 0~100점을 매기고, **핏 이유 3줄 + 우려 1줄**을 씁니다. |
| 🔎 **회사 사이트 교차 확인** | 플랫폼 공고를 회사 공식 채용 페이지(자체 사이트, 그리팅·나인하이어 등)에서 다시 찾아 **진행 여부·마감일·요건 차이**를 확인합니다. 회사 쪽에서 이미 마감됐으면 빼 줍니다. |
| ⏰ **D-day 중심 브리핑** | 마감 임박(D-3) → 오늘의 추천 → 상시채용. 플랫폼과 회사 사이트 마감일이 다르면 **더 빠른 날짜** 기준. 이전에 받은 공고도 마감이 다가오면 다시 알려 줍니다. |
| 🌏 **여러 나라, 원하는 언어** | 한국·미국·캐나다·호주·일본 중 고르고(복수 가능), 브리핑과 Claude의 평가 문구를 한국어·영어·일본어로. 해외 공고는 비자 스폰서십까지 따져 봅니다. |
| 🧭 **나에게 맞는 질문** | 커리어 단계(학생·신입·주니어~시니어·리드·임원·경력 전환·경력 복귀)와 나라별 취업 문화(정규직·포괄임금·병역특례·공채, 新卒/中途·在留資格, 취업 자격·base/TC 등)에 맞춰 체계적으로 묻고, 평가 가중치도 단계와 우선순위에 맞춥니다. |
| 📮 **원하는 채널, 원하는 시간** | 메일·슬랙·디스코드·텔레그램 중 골라서(복수 가능), 하루 한 번이든 여러 번이든. 첫 알림은 전체 브리핑, 이후엔 새 공고가 있을 때만. |
| 🙋 **나에게 맞춘 조건** | 기업 규모, 최소 연봉, 지역, 연차, 근무 형태, 제외 기업·키워드를 스킬이 대화로 물어보고 저장합니다. |
| 🔒 **내 PC에서만** | 이력서·계정·토큰은 로컬에만. 서버도 회원가입도 없습니다. |

<table><tr>
<td><img src="docs/images/briefing.png" width="420" alt="데스크톱 메일"></td>
<td><img src="docs/images/mobile.png" width="240" alt="모바일 메일"></td>
</tr></table>

<sub>스크린샷의 회사·공고는 모두 가상 데이터입니다.</sub>

## 🚀 5분 설치

**필요한 것**: [Claude Code](https://claude.com/claude-code)(로그인된 `claude` CLI), [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3.10+

```bash
git clone https://github.com/hasune/job-fit-matcher && cd job-fit-matcher
uv sync
claude
```
Claude Code 안에서 이렇게 말하면 끝입니다.
```
나한테 맞는 채용 공고 찾아줘
```
스킬이 순서대로 안내합니다: 이력서 경로 → 프로필 확인 → 희망 조건(기업 규모·연봉·지역·채널·알림 시각) → 미리보기 → 발송 → **"매일 자동으로 받아 볼까요?"**

<details>
<summary>스킬 없이 CLI로 직접 하기</summary>

```bash
cp .env.example .env                          # 알림 채널 정보 (커밋되지 않음)
cp examples/preferences.ko.yaml preferences.yaml  # 국가·언어·사이트·조건·채널·시각 (영문 예시: preferences.example.yaml)
uv run jobfit profile ~/path/to/resume/       # PDF/DOCX/MD → profile.yaml (확인 후 수정)
uv run jobfit doctor                          # 설정 점검
uv run jobfit preview-mail --send             # 가상 데이터로 채널 확인
uv run jobfit run --dry-run                   # 실제 수집·평가, 발송 없이 미리보기
uv run jobfit run                             # 발송
uv run jobfit schedule install                # notify.times 에 맞춰 매일 자동 실행
```
</details>

## ⚙️ 어떻게 동작하나요

```
 이력서·경력기술서·자기소개서 ──► 프로필 (사용자 확인)
 희망 조건 인터뷰 ────────────► preferences.yaml
                │
                ▼
 공고 탐색 ── 웹 검색(키 불필요) · 사람인 공식 API · 원티드 링크
                │
                ▼
 희망 조건으로 거르기(마감·연봉·근무 형태·제외 목록) ──► Claude 적합도 평가
                │
                ▼  추천 기준(기본 75점) 이상만
 회사 공식 채용 페이지에서 다시 확인 (모집 중인지·마감일·다른 점·지원 경로)
                │
                ▼
 브리핑 ──► 메일 / 슬랙 / 디스코드 / 텔레그램   +  로컬 SQLite 기록
```

- 평가·확인은 사용자의 Claude Code 로그인으로 `claude -p`를 호출합니다(별도 API 키 불필요).
- 평가 호출은 **도구를 모두 끈 상태**, 회사 사이트 확인은 **웹 검색·페이지 읽기만 허용**합니다. 공고 본문에 숨은 지시문이 명령 실행으로 이어지지 않으며, 로그인·지원·폼 제출은 하지 않습니다.
- 이미 평가한 공고는 다시 평가하지 않고, 이미 보낸 공고는 다시 보내지 않습니다. 공고 원문은 로컬에 남아 공고가 내려가도 볼 수 있습니다.

## 📡 공고 소스

원칙: **공식 API 우선, 플랫폼은 단서로, 원문은 회사 공식 채용 페이지에서.** 차단 우회는 하지 않습니다.

| 소스 | 국가 | 필요한 것 | 방식 |
|---|---|---|---|
| 🔎 웹 검색 (`websearch`) | 전체 | 없음 | 검색엔진으로 공고를 찾고, 회사 공식 페이지·ATS는 직접 읽음. 링크드인·인디드·리멤버·잡코리아·SEEK·doda 등은 **단서로만** 쓰고 같은 공고를 회사 공식 페이지에서 찾아 확인 |
| 👀 관심 기업 감시 (`watch_companies`) | 전체 | 없음 | 매 실행 회사 공식 채용 페이지를 직접 확인. 하루 만에 내려가는 공고 대비 |
| 🧩 ATS 공식 API | 🇺🇸🇨🇦🇦🇺 등 | 없음 | Greenhouse·Lever·Ashby 공개 공고 API — 원문을 정확하고 빠르게 (Claude 호출 없음) |
| 사람인 (`saramin`) | 🇰🇷 | [오픈 API 키](https://oapi.saramin.co.kr) | 공식 채용공고 검색 API |
| 원티드 (`wanted`) | 🇰🇷 | 없음 | 웹 검색으로 찾았거나 직접 넣은 공고 링크의 상세만 조회 |
| 피플앤잡 | 🇰🇷 외국계 | 없음 | robots.txt 가 AI 에이전트의 공고 상세 접근을 명시 허용 → 공고 1페이지만 읽음 |

## 📮 알림 채널

`preferences.yaml`:
```yaml
language: ko                        # ko | en | ja
countries: [kr]                     # kr, us, ca, au, jp
notify:
  channels: [email, telegram]       # email, slack, discord, telegram
  times: ["08:00", "18:00"]         # 하루 여러 번 가능
```

| 채널 | `.env` 설정 |
|---|---|
| 메일 | `NOTIFY_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` (Gmail은 앱 비밀번호) |
| 슬랙 | `SLACK_WEBHOOK_URL` (Incoming Webhooks) |
| 디스코드 | `DISCORD_WEBHOOK_URL` (채널 설정 → 연동 → 웹후크) |
| 텔레그램 | `TELEGRAM_BOT_TOKEN` (@BotFather), `TELEGRAM_CHAT_ID` |

자동 실행: macOS는 launchd(잠자기 중이면 깨어난 직후 실행), Linux는 cron, Windows는 작업 스케줄러 명령을 안내합니다.

## 💸 사용량과 비용

실제 실행으로 측정한 값입니다(2026년 11월, 모델 `sonnet`). Claude **Pro/Max 구독**이라면 호출마다 요금이 나가지 않고 구독 사용 한도에서 차감되며, **API 키**를 쓰면 아래 금액이 실제 요금입니다.

| 실행 | 시간 | Claude 호출 | API 요금 환산 |
|---|---|---|---|
| 🇰🇷 한국, 웹 검색 + 관심 기업 1곳 | 8.3분 | 20회 | 약 $2.25 |
| 🇺🇸 미국, 웹 검색 + ATS 보드 2곳 | 5.9분 | 26회 | 약 $1.66 |

단계별(대략): 공고 탐색 검색 $0.6~1.1 · 페이지 읽기 $0.04~0.05 · 적합도 평가 공고당 $0.03~0.04 · 단서 확인/관심 기업/회사 사이트 교차 확인 각 $0.2~0.3 · **ATS 보드(Greenhouse·Lever·Ashby)는 무료**(공식 API, AI 호출 없음). 이미 평가한 공고는 다시 평가하지 않아 실행을 거듭할수록 줄어듭니다.

매일 1회 기준 보통 **5~15분, API 요금 환산 $1.5~3**(월 $45~90) 정도입니다. 줄이려면 `.env` 의 `MAX_DETAILS`·`MAX_VERIFY` 를 낮추거나, 관심 기업을 `ats:` 보드로 지정하거나, 추천 기준 점수 `FIT_THRESHOLD` 를 높이거나(확인할 공고가 줄어듦), `JOBFIT_MODEL=haiku` 로 바꾸세요. 실행마다 사용량이 출력되고 `data/jobfit.db` 에 기록됩니다.

## 🔒 개인정보·보안
- `.env`, `inputs/`, `profile.yaml`, `preferences.yaml`, `data/` 는 `.gitignore`에 포함되어 커밋되지 않습니다.
- 비밀 값(비밀번호·웹훅·토큰·API 키)은 로그와 알림에 출력하지 않습니다.
- 이력서·공고 내용은 평가를 위해 사용자의 Claude 계정으로 전송됩니다.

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

## 🗺 로드맵
- [x] 프로필 추출·희망 조건 인터뷰, Claude 적합도 평가
- [x] 웹 검색 탐색, 사람인 공식 API, 원티드 링크
- [x] 회사 채용 사이트 교차 확인, D-day 브리핑
- [x] 메일·슬랙·디스코드·텔레그램, 하루 여러 번 자동 실행
- [x] 글로벌: 미국·캐나다·호주·일본, 한국어·영어·일본어 브리핑, ATS 공식 API
- [ ] Adzuna 등 공식 집계 API (키 발급형)
- [x] CLI 메시지 다국어화 (한국어·영어·일본어)
- [x] 출처 간 중복 공고 병합 · Docker E2E 검사 환경
- [ ] 로그인 모드: 추천 공고·지원 이력 반영
- [ ] 지원 결과 피드백으로 평가 개선

**MCP 연계 (선택 사항)**: 쓰고 싶은 사람만 켜는 옵트인입니다. 없어도 지금처럼 동작합니다. ([설계 메모](docs/DESIGN.md#mcp-연계-로드맵-설계-메모))
1. [ ] **Gmail MCP**: 연결된 Gmail로 브리핑을 보냅니다. SMTP·앱 비밀번호 설정이 필요 없습니다.
2. [ ] **Google Calendar MCP**: 관심 표시한 공고의 마감일을 캘린더에 등록합니다.
3. [ ] **Notion / Google Sheets MCP**: 지원 현황표(관심 → 지원 → 면접 → 결과)를 기록합니다.

## 🤝 기여
버그 제보·아이디어·새 소스/채널 PR 모두 환영합니다. [CONTRIBUTING.md](CONTRIBUTING.md)를 먼저 읽어 주세요. 특히 **차단 우회 없는 수집 원칙**을 지켜 주세요.

이 프로젝트가 구직에 도움이 됐다면 ⭐ 하나 눌러 주세요. 다른 구직자에게도 닿는 데 큰 힘이 됩니다.

## 📄 라이선스
[MIT](LICENSE) · 설계 문서: [docs/DESIGN.md](docs/DESIGN.md) · 스펙: [SPEC.md](SPEC.md)
