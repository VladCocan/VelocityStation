# Background Worker

The Phase 8 worker is a separate Compose service named `worker`.

## Behavior

- Uses the same backend image as the API service.
- Runs one ingest plus recompute cycle immediately on startup.
- Sleeps for `WORKER_POLL_INTERVAL_SECONDS` between cycles.
- Uses `WORKER_SEED_START` and increments the seed by one per cycle.
- Invalidates cached region, item, and opportunity responses through the existing backend services.

## Enable

```bash
docker compose --profile worker up --build -d
```

## Disable

```bash
docker compose stop worker
```

To run the stack again without the worker, start only the default services:

```bash
docker compose up --build -d backend frontend db redis
```

## Worker Environment

Defined in `backend/.env`:

- `WORKER_PROVIDER`
- `WORKER_POLL_INTERVAL_SECONDS`
- `WORKER_SEED_START`
- `WORKER_MIN_PROFIT_PER_UNIT`
- `WORKER_BROKER_FEE_PERCENT`
- `WORKER_TRANSACTION_TAX_PERCENT`
- `WORKER_HAULING_BUFFER_PERCENT`