# eve-trader

VelocityStation is a Docker-first EVE trading workspace with a FastAPI backend, a Next.js frontend, PostgreSQL, Redis, a periodic worker, authenticated user accounts, watchlists, alerting, linked-character sync, notifications, analytics, and plan enforcement.

## Services

- `frontend`: Next.js 14 App Router app on port `3000`
- `backend`: FastAPI app on port `8000`
- `db`: PostgreSQL 16 with a named volume
- `redis`: Redis 7

By default, the containers keep their internal ports (`3000` and `8000`) and publish to host ports `13000` and `18000` to avoid common local conflicts. You can override them with the root `.env`, while service-specific settings live in `backend/.env` and `frontend/.env`.

## Quick Start

1. Create the runtime environment files:

   ```bash
   cp .env.example .env
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```

2. Build and start the full stack:

   ```bash
   docker compose up --build
   ```

3. Open the apps:

- Frontend: `http://localhost:13000`
- Backend health: `http://localhost:18000/health`
- Backend readiness: `http://localhost:18000/ready`
- Backend metrics: `http://localhost:18000/metrics`

## Validation

Run these commands from the repository root:

```bash
docker compose config
docker compose up --build -d
docker compose ps
docker compose logs backend --tail=50
docker compose logs frontend --tail=50
docker compose down
```

The frontend now exposes a public landing page plus authenticated `/login`, `/register`, `/dashboard`, and `/account` routes.

## Tests And DX

This repo stays Docker-first for development and verification.

Useful commands:

```bash
make up
make ps
make lint
make format-check
make quality
make backend-test
make frontend-smoke
make ingest
make recompute
make down
```

Phase 9 quality checks are Docker-only. The backend uses Ruff for linting and format verification. The frontend uses Next.js ESLint, TypeScript type-checking, and Prettier format verification.

## Provider Selection

Phase 11 keeps `mock` as the default market provider and adds bounded live ESI ingestion.

- Default provider comes from `MARKET_DATA_PROVIDER` and defaults to `mock`
- Request payloads for `POST /api/v1/market/ingest` may override that default with `mock` or `esi`
- Live ESI ingestion is bounded by configured regions, item types, page count, and batch size
- `WORKER_PROVIDER` can be set to `esi`, but `mock` remains the safe default fallback

## Live ESI Ingestion

Phase 11 adds public ESI market ingestion for configured regions and item types only.

- `ESI_REGION_IDS` or `ESI_REGION_NAMES` controls which regions are queried
- `ESI_ITEM_TYPE_IDS` is optional when active item types already exist in PostgreSQL
- `ESI_INGESTION_MODE=orders+history` uses public market history to derive `daily_volume_estimate`
- if history is unavailable or disabled, `daily_volume_estimate` falls back to a conservative approximation derived from remaining visible order volume
- the app does not ingest the full universe by default

## Background Worker

Phase 8 adds a separate `worker` container that reuses the backend image and runs periodic ingest plus recompute cycles.

- Disabled by default: `docker compose up --build -d`
- Enabled explicitly: `docker compose --profile worker up --build -d`
- Stop only the worker: `docker compose stop worker`
- Return to the default stack: `docker compose up --build -d backend frontend db redis`

When enabled, the worker runs one cycle immediately on startup, then sleeps for `WORKER_POLL_INTERVAL_SECONDS` before the next cycle. The current worker uses the mock provider and writes fresh snapshots plus recomputed opportunities directly into PostgreSQL.

## Product Surface

The current stack includes:

- Session-based auth with onboarding state and account management.
- User-scoped watchlists, saved filters, alert rules, and generated alerts.
- Linked EVE character support with mock or live sync paths for wallet, orders, and assets.
- Opportunity analytics, route history, notification channels, delivery logs, and plan entitlements.
- Mock billing checkout and webhook handling for free and pro plans.

The worker can now evaluate alert rules after each ingest and recompute cycle.

- Keep it enabled with `WORKER_ALERT_EVALUATION_ENABLED=true`
- Disable it in development with `WORKER_ALERT_EVALUATION_ENABLED=false`
- Alert evaluation follows the existing worker schedule controlled by `WORKER_POLL_INTERVAL_SECONDS`

The worker can also sync character data and process notifications.

- `WORKER_CHARACTER_SYNC_ENABLED=true` enables per-user wallet, orders, and assets sync.
- `WORKER_NOTIFICATIONS_ENABLED=true` enables queued notification processing.

Direct Docker-only test command:

```bash
docker compose up --build -d backend db redis
docker compose exec backend pytest
```

Direct Docker-only quality commands:

```bash
docker compose up --build -d backend db redis
docker compose exec -T backend ruff check app tests
docker compose exec -T backend ruff format --check app tests

docker compose up --build -d frontend backend db redis
docker compose exec -T frontend npm run lint
docker compose exec -T frontend npm run typecheck
docker compose exec -T frontend npm run format:check
```

Direct Docker-only provider selection checks:

```bash
docker compose up --build -d backend db redis
docker compose exec -T backend python -c "import json, urllib.request; request = urllib.request.Request('http://127.0.0.1:8000/api/v1/market/ingest', data=json.dumps({'seed': 77}).encode(), headers={'Content-Type': 'application/json'}, method='POST'); print(urllib.request.urlopen(request).read().decode())"
```

Direct Docker-only full-stack checks:

```bash
docker compose up --build -d backend frontend db redis
docker compose exec -T backend alembic upgrade head
docker compose exec -T backend pytest
docker compose exec -T frontend npm run smoke
```

Direct Docker-only live ESI admin checks:

```bash
docker compose up --build -d backend db redis
docker compose exec -T backend python -c "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:8000/api/v1/admin/esi/config-check').read().decode())"
docker compose exec -T backend python -c "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:8000/api/v1/admin/esi/status').read().decode())"
docker compose exec -T backend python -c "import json, urllib.request; request = urllib.request.Request('http://127.0.0.1:8000/api/v1/admin/ingest/live', data=json.dumps({'recompute': True}).encode(), headers={'Content-Type': 'application/json'}, method='POST'); print(urllib.request.urlopen(request).read().decode())"
```

Direct Docker-only frontend smoke command:

```bash
docker compose up --build -d frontend backend db redis
docker compose exec -T frontend npm run smoke
```
