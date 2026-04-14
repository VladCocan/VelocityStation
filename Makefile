COMPOSE := docker compose

.PHONY: up down logs ps build backend-lint backend-format-check backend-test frontend-lint frontend-typecheck frontend-format-check frontend-smoke lint format-check api-smoke smoke quality ingest recompute

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f --tail=100

ps:
	$(COMPOSE) ps

build:
	$(COMPOSE) build

backend-lint:
	$(COMPOSE) up --build -d backend db redis
	$(COMPOSE) exec -T backend ruff check app tests

backend-format-check:
	$(COMPOSE) up --build -d backend db redis
	$(COMPOSE) exec -T backend ruff format --check app tests

backend-test:
	$(COMPOSE) up --build -d backend db redis
	$(COMPOSE) exec -T backend pytest

frontend-lint:
	$(COMPOSE) up --build -d frontend backend db redis
	$(COMPOSE) exec -T frontend npm run lint

frontend-typecheck:
	$(COMPOSE) up --build -d frontend backend db redis
	$(COMPOSE) exec -T frontend npm run typecheck

frontend-format-check:
	$(COMPOSE) up --build -d frontend backend db redis
	$(COMPOSE) exec -T frontend npm run format:check

frontend-smoke:
	$(COMPOSE) up --build -d frontend backend db redis
	$(COMPOSE) exec -T frontend npm run smoke

lint: backend-lint frontend-lint frontend-typecheck

format-check: backend-format-check frontend-format-check

api-smoke:
	$(COMPOSE) up --build -d backend db redis
	$(COMPOSE) exec -T backend python -c "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:8000/health').read().decode())"

smoke: api-smoke frontend-smoke

quality: lint format-check backend-test frontend-smoke

ingest:
	$(COMPOSE) exec backend python -c "import json, urllib.request; request = urllib.request.Request('http://127.0.0.1:8000/api/v1/market/ingest', data=json.dumps({'provider': 'mock', 'seed': 321}).encode(), headers={'Content-Type': 'application/json'}, method='POST'); print(urllib.request.urlopen(request).read().decode())"

recompute:
	$(COMPOSE) exec backend python -c "import json, urllib.request; request = urllib.request.Request('http://127.0.0.1:8000/api/v1/opportunities/recompute', data=json.dumps({'fees': {'broker_fee_percent': '1.25', 'transaction_tax_percent': '3.20', 'hauling_buffer_percent': '0.40'}, 'min_profit_per_unit': '10.00'}).encode(), headers={'Content-Type': 'application/json'}, method='POST'); print(urllib.request.urlopen(request).read().decode())"
