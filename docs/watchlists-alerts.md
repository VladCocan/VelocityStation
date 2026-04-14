# Watchlists, Saved Filters, And Alerts

Phase 12 adds light persistence without full authentication.

## Scope Model

- All records use the temporary scope value `default`
- This is a pre-auth placeholder and will be migrated to user ownership in Phase 13
- The backend exposes `scope_type` explicitly so the model can be upgraded later without changing every API shape

## Watchlists

- `watchlists` store named collections of tracked item types
- `watchlist_items` reference the existing `item_types` table
- The dashboard can add opportunity rows directly into a selected watchlist

API surface:

- `GET /api/v1/watchlists`
- `POST /api/v1/watchlists`
- `GET /api/v1/watchlists/{id}`
- `PATCH /api/v1/watchlists/{id}`
- `DELETE /api/v1/watchlists/{id}`
- `POST /api/v1/watchlists/{id}/items`
- `DELETE /api/v1/watchlists/{id}/items/{watchlist_item_id}`

## Saved Filters

- `saved_filters` persist the current dashboard filter state as validated JSON
- The dashboard re-applies them by rebuilding the existing URL query string

API surface:

- `GET /api/v1/saved-filters`
- `POST /api/v1/saved-filters`
- `GET /api/v1/saved-filters/{id}`
- `PATCH /api/v1/saved-filters/{id}`
- `DELETE /api/v1/saved-filters/{id}`

## Alert Rules And Generated Alerts

- `alert_rules` store validated threshold JSON for opportunity evaluation
- `generated_alerts` persist evaluation hits for manual review in the dashboard
- Supported rule fields in this phase:
  - minimum net profit
  - minimum margin percent
  - maximum capital required
  - minimum daily volume
  - minimum profit per cubic meter
  - item allowlist
  - source region
  - target region

### Deduplication Strategy

- Alerts are deduplicated per rule, snapshot, item, source region, and target region
- Re-running evaluation for the same snapshot does not create duplicate rows for the same route
- A new snapshot may create a new alert if the opportunity still matches the rule

### Worker Behavior

- The worker still performs ingest and recompute on its existing schedule
- When `WORKER_ALERT_EVALUATION_ENABLED=true`, it evaluates enabled alert rules after recompute
- Disable scheduled alert evaluation by setting `WORKER_ALERT_EVALUATION_ENABLED=false`

API surface:

- `GET /api/v1/alerts/rules`
- `POST /api/v1/alerts/rules`
- `GET /api/v1/alerts/rules/{id}`
- `PATCH /api/v1/alerts/rules/{id}`
- `DELETE /api/v1/alerts/rules/{id}`
- `POST /api/v1/alerts/evaluate`
- `GET /api/v1/alerts`
- `PATCH /api/v1/alerts/{id}/read`
- `PATCH /api/v1/alerts/read-all`

## Limitations

- There is no authentication or user ownership yet
- Alerts are stored in-app only; there are no email, Discord, Slack, or push integrations
- Saved filters currently mirror the dashboard query model only
- Region-specific alert rule creation is available through the API, but the dashboard keeps Phase 12 UI minimal and threshold-focused