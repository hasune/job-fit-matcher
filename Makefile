# 로컬 개발 편의 타깃
COMPOSE = docker compose -f e2e/compose.yaml

.PHONY: test e2e e2e-ui e2e-down e2e-real

test:
	uv run pytest -q

# Docker 기반 E2E (가짜 Claude, 외부 네트워크 차단, 가상 데이터)
e2e:
	mkdir -p e2e/artifacts
	$(COMPOSE) build
	$(COMPOSE) up -d --force-recreate --wait mock mailpit
	$(COMPOSE) run --rm runner

# Mailpit 웹 UI 로 발송된 메일 눈으로 확인: http://localhost:8025
e2e-ui:
	$(COMPOSE) up -d mailpit

e2e-down:
	$(COMPOSE) down -v

# 옵트인: 진짜 Claude 로 소량 스모크 (구독 한도/요금 사용, 웹 도구 없음)
e2e-real:
	E2E_REAL=1 uv run pytest -q e2e/real
