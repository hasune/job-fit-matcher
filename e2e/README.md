# E2E 검사 환경 (Docker)

실제 사이트, 실제 메일 발송, 실제 사용자 데이터 없이 전체 흐름을 검사합니다.
흐름: 수집 → 필터 → 평가 → 교차 확인 → 브리핑 → 4개 채널 발송.

```bash
make e2e        # 빌드 → 목 서버·Mailpit 기동 → 테스트 168개 (약 4분)
make e2e-ui     # Mailpit 웹 UI: http://localhost:8025 (발송된 메일을 눈으로 확인)
make e2e-down   # 정리
make e2e-real   # 옵트인: 진짜 Claude 스모크 3회 (출력 언어·주입 내성), 도구·웹 없음
```

| 구성 | 역할 |
|---|---|
| `mailpit` | SMTP(STARTTLS, 테스트용 자체 서명 인증서) 수신과 API. 헤더·인코딩·HTML·첨부를 검사합니다 |
| `mock` (`mock/server.py`) | 가짜 원티드·사람인 API·Greenhouse·Lever·Ashby·회사 채용 페이지를 흉내 냅니다. 슬랙·디스코드·텔레그램 웹훅도 받는데, 각 플랫폼의 길이 제한과 형식 규칙을 어기면 실제 서비스처럼 4xx로 거절합니다 |
| `fake_claude/claude` | `claude -p` 대역입니다. 스키마로 호출 종류를 알아내고, 프롬프트가 지정한 출력 언어를 따릅니다. 지정이 없으면 한국어로 써서 지정 누락을 드러냅니다. 장애 주입(`broken_json`, `truncated`, `timeout` 등)이 가능하고, 모든 호출을 기록합니다 |
| `runner` | pytest와 Playwright(Chromium)로 메일 HTML을 데스크톱·모바일 폭으로 찍어 `artifacts/`에 남깁니다 |

- 러너와 목 서버는 `internal` 네트워크에만 붙어 있어 외부 인터넷에 나가지 못합니다.
- 시나리오(`scenario.py`)의 회사·공고·인물은 모두 가상입니다.
- 찾은 버그와 판단 메모는 [BUGS.md](BUGS.md)에 있습니다.
- 디버그용으로 한 조합을 덤프하려면: `docker compose -f e2e/compose.yaml run --rm runner python3 /repo/e2e/tools/dump.py kr ko`
