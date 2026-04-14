# ESI Provider

Phase 11 upgrades the non-default ESI path into a bounded live market-data integration while keeping the working mock-first path intact.

## Current State

- `MARKET_DATA_PROVIDER=mock` remains the default and should stay that way for normal validation.
- `provider=esi` is accepted by `POST /api/v1/market/ingest`.
- The backend resolves the provider from the request payload first, then falls back to `MARKET_DATA_PROVIDER`.
- Live ingestion is bounded by configured regions, item types, page count, and batch size.
- The live admin endpoint can ingest and recompute opportunities in one step.

## Added Configuration

- `MARKET_DATA_PROVIDER`
- `ESI_BASE_URL`
- `ESI_USER_AGENT`
- `ESI_TIMEOUT_SECONDS`
- `ESI_MAX_RETRIES`
- `ESI_RETRY_BACKOFF_SECONDS`
- `ESI_REGION_IDS`
- `ESI_REGION_NAMES`
- `ESI_ITEM_TYPE_IDS`
- `ESI_MAX_PAGES`
- `ESI_BATCH_SIZE`
- `ESI_INGESTION_MODE`

## Admin Endpoints

- `GET /api/v1/admin/esi/config-check`
- `GET /api/v1/admin/esi/status`
- `POST /api/v1/admin/ingest/live`

## Daily Volume

- When `ESI_INGESTION_MODE=orders+history`, the integration uses public ESI market history and computes a simple trailing average daily volume estimate.
- When history is disabled or unavailable, the integration falls back to an approximation derived from remaining visible order volume.
- The fallback is a bounded trading heuristic, not a precise historical metric.

## Next TODOs

- Improve caching for repeated ESI metadata lookups across worker cycles.
- Add more nuanced rate-limit handling if the integration broadens beyond the conservative defaults.
- Consider persisting additional live-market statistics if later opportunity scoring needs them.
- Keep Redis invalidation and opportunity recompute behavior unchanged as the live integration expands.