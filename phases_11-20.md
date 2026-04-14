# EVE Trader — Post-MVP Phases 11–20

Below are the next implementation phases for the `eve-trader` project, collected into a **single file**.

---

# PHASE 11 — Live EVE ESI integration

```text
You are acting as a senior backend/platform engineer inside my VS Code workspace.

We already have phases 1–10 implemented for the `eve-trader` project. The project is a Docker-first monorepo with:
- frontend: Next.js
- backend: FastAPI
- db: PostgreSQL
- cache: Redis
- optional worker container

Your task now is to implement PHASE 11 only:
LIVE EVE ESI MARKET INTEGRATION

Critical operating rules:
- Everything must continue to run in Docker only.
- Do not assume local Node, Python, PostgreSQL, Redis, or system packages.
- Do not tell me to run python, pip, npm, alembic, or pytest directly on the host.
- All commands must be Docker-based, preferably with `docker compose`.
- Make small, controlled edits.
- Keep the repository working at the end of this phase.
- Do not break the existing mock provider flow.
- Keep the mock provider as a fallback/default if live ESI is not configured.
- Before making changes, show the planned file tree changes for this phase.
- Then make the changes.
- Then summarize what changed.
- Then give exact Docker commands to validate.
- Then give a short validation checklist.
- Then stop and wait for approval.

Context:
The app already supports:
- normalized database schema
- mock market data provider
- ingestion pipeline
- opportunity computation
- frontend dashboard
- Docker Compose workflow
- optional worker
- tests and docs

PHASE 11 objective:
Add real EVE ESI market data ingestion in a safe, extensible way, while preserving the existing architecture.

High-level goals:
1. Add a real ESI market data provider implementation
2. Keep provider selection env-driven
3. Preserve the mock provider as fallback/default
4. Add support for pulling market order data or market history summaries from ESI
5. Normalize live data into the existing schema
6. Make ingestion robust with retries, timeouts, pagination handling, and logging
7. Keep rate-limiting and cache awareness in mind
8. Do not add user authentication or EVE SSO in this phase
9. Do not implement character-specific private endpoints in this phase
10. Keep everything runnable through Docker Compose

Implementation requirements:

A. Provider architecture
- Reuse the existing market data provider abstraction if present
- If needed, refine it carefully without breaking current mock ingestion
- Add a new provider class for ESI, for example:
  - `EsiMarketDataProvider`
- Provider selection must be env-based, for example:
  - `MARKET_DATA_PROVIDER=mock`
  - `MARKET_DATA_PROVIDER=esi`
- If ESI is selected but config is incomplete, fail clearly and safely

B. ESI scope for this phase
Implement public market-data integration only.
No auth-required endpoints in this phase.

Support at least:
- regions lookup for configured regions
- item/type selection from existing seeded items or configured item IDs
- market order summary retrieval from ESI public market endpoints
- optionally market history retrieval if helpful for daily volume estimation

The goal is not to mirror all ESI functionality.
The goal is to ingest enough live data to compute realistic trading opportunities.

C. Config-driven ingestion
Add environment variables for:
- provider selection
- ESI base URL
- ESI user agent
- request timeout
- retry count
- retry backoff
- configured source and target region IDs or region names
- optional item allowlist
- optional max pages per region/type fetch
- optional batch size
- optional ingestion mode

Example config ideas:
- `MARKET_DATA_PROVIDER=esi`
- `ESI_BASE_URL=https://esi.evetech.net/latest`
- `ESI_USER_AGENT=eve-trader/0.1`
- `ESI_TIMEOUT_SECONDS=20`
- `ESI_MAX_RETRIES=3`
- `ESI_RETRY_BACKOFF_SECONDS=1.5`
- `ESI_REGION_IDS=10000002,10000043`
- `ESI_ITEM_TYPE_IDS=34,35,36`
- `ESI_MAX_PAGES=10`

Use the project’s existing settings/config system.
Update `.env.example` and docs.

D. Backend ESI client
Create a dedicated ESI HTTP client/service layer.
Requirements:
- use `httpx`
- set explicit timeout
- set User-Agent header
- handle non-200 responses cleanly
- support retries with exponential or progressive backoff
- handle pagination using ESI headers where needed
- log request failures meaningfully
- keep the client testable and isolated

E. Data ingestion behavior
Implement a live ingestion flow that:
1. loads configured regions
2. loads selected item types
3. queries ESI market data
4. computes order summaries needed by the existing schema
5. writes snapshots and market summary records
6. reuses the existing opportunity engine afterward

The ingestion should produce:
- buy_max
- sell_min
- buy_volume
- sell_volume
- daily_volume_estimate where possible

If exact daily volume is not available from the chosen endpoint:
- either derive it from market history if implemented
- or clearly document the fallback approximation

F. API endpoints
Add admin endpoints for this phase, under existing versioned API structure, such as:
- POST `/api/v1/admin/ingest/live`
- GET `/api/v1/admin/esi/status`
- GET `/api/v1/admin/esi/config-check`

Behavior:
- `config-check` should report whether live ESI mode is correctly configured
- `status` should report provider selection, base URL, and basic connectivity status
- `ingest/live` should trigger live ingestion safely

Do not expose secrets because there should be none in this phase.
Keep responses clear and structured.

G. Worker integration
If a worker/scheduler already exists:
- add support for running live ingestion in scheduled mode
- make it config-driven
- do not remove mock mode support
- document how to switch worker between mock and ESI modes

H. Safety and performance
- Do not hammer ESI unnecessarily
- Add sensible caching for region/item lookups if helpful
- Avoid refetching static metadata repeatedly
- Keep ingestion bounded by configured region IDs and item IDs
- Do not try to ingest the whole universe by default
- Keep defaults conservative and demo-friendly

I. Error handling
- If ESI is down, the app should fail gracefully
- Ingestion failures must not corrupt existing data
- Log failures clearly
- Partial failures should be visible
- Keep transactional boundaries reasonable

J. Tests
Add or update backend tests for:
- provider selection
- config validation
- ESI client response handling
- ingestion summary logic from mocked ESI responses
Do not depend on live ESI in tests.
Mock ESI HTTP calls.

K. Documentation
Update docs to include:
- how to enable ESI provider
- required environment variables
- how to run live ingestion from Docker
- limitations of the current live integration
- how daily volume is derived
- what is still TODO for later phases

L. Non-goals for this phase
Do NOT implement:
- EVE SSO
- character wallet access
- user assets
- player orders
- authenticated private endpoints
- full market universe ingestion
- advanced production deployment changes

Coding standards:
- preserve current architecture
- keep abstractions modest
- use strong typing
- keep function names explicit
- validate config clearly
- prefer simple, readable code over clever code
- preserve backward compatibility with the mock provider

Execution format for this phase:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Validation expectations:
By the end of this phase I want to be able to:
- switch provider using env vars
- bring the stack up with Docker Compose
- trigger live ingestion through a Docker-based workflow
- inspect ESI config/health endpoints
- compute opportunities using live-ingested data
- still switch back to mock mode without code changes

Now start with PHASE 11 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 12 — Watchlists, saved filters, and alerts

```text
You are acting as a senior full-stack product engineer inside my VS Code workspace.

We already have phases 1–11 implemented for the `eve-trader` project. The project is a Docker-first monorepo with frontend, backend, PostgreSQL, Redis, and optional worker services.

Your task now is to implement PHASE 12 only:
WATCHLISTS, SAVED FILTERS, AND ALERTS

Critical operating rules:
- Everything must continue to run in Docker only.
- Do not assume local runtimes or tools outside Docker.
- All commands must be Docker-based, preferably with `docker compose`.
- Make small, controlled edits.
- Keep the repository working at the end of this phase.
- Do not break existing mock or ESI ingestion flows.
- Before making changes, show the planned file tree changes for this phase.
- Then make the changes.
- Then summarize what changed.
- Then give exact Docker commands to validate.
- Then give a short validation checklist.
- Then stop and wait for approval.

Phase objective:
Add user-light persistence features without full auth:
- saved watchlists
- saved filters
- alert rules based on trade opportunities
- alert generation in backend
- basic frontend management UI

Important constraint:
This phase does NOT add full authentication yet.
Design persistence in a way that can support user accounts later, but for now use a simple local profile model or a default workspace scope.

Required features:

A. Data model
Add database support for:
- watchlists
- watchlist_items
- saved_filters
- alert_rules
- generated_alerts

Suggested shape:
- watchlists: id, name, description, scope_type, created_at, updated_at
- watchlist_items: id, watchlist_id, item_type_id, notes, created_at
- saved_filters: id, name, scope_type, filter_json, created_at, updated_at
- alert_rules: id, name, is_enabled, scope_type, rule_json, created_at, updated_at, last_evaluated_at
- generated_alerts: id, alert_rule_id, item_type_id, source_region_id, target_region_id, payload_json, triggered_at, is_read

Use normalized relations where practical, but allow JSON fields for flexible rules and saved filters.

B. Backend API
Add versioned REST endpoints for:
- CRUD watchlists
- add/remove items from watchlists
- CRUD saved filters
- CRUD alert rules
- list generated alerts
- mark alert as read
- mark all alerts as read for a scope if needed

Keep request/response payloads explicit and validated.

C. Rule capabilities
Support alert rules based on at least:
- min net profit
- min margin percent
- max capital required
- min daily volume
- min profit per m3
- item allowlist
- source region
- target region

Store rule conditions in a clean JSON structure validated by Pydantic schemas.

D. Alert generation
Add backend service logic to:
- evaluate enabled alert rules against computed trade opportunities
- generate new alert rows
- avoid spamming duplicate alerts too aggressively
- define and document a deduplication strategy
- allow scheduled evaluation via worker if worker exists
- also allow manual evaluation via admin endpoint

Suggested endpoints:
- POST `/api/v1/alerts/evaluate`
- GET `/api/v1/alerts`
- PATCH `/api/v1/alerts/{id}/read`

E. Frontend UI
Add pages or dashboard sections for:
- watchlists
- saved filters
- alerts
- ability to save current filter set from the dashboard
- ability to apply a saved filter back to the opportunities view
- ability to create a simple alert rule from current filters

Keep UI simple and functional.
Do not over-design.
Use the existing design system and patterns if present.

F. Scope model
Because there is no auth yet:
- use a default scope such as `default`
- or implement a simple workspace model
- document clearly that this is a temporary pre-auth persistence strategy

G. Worker integration
If the worker exists:
- add alert evaluation as a scheduled job
- make schedule config-driven
- keep logs readable
- document how to disable alert evaluation in development

H. Tests
Add or update tests for:
- CRUD API for watchlists
- saved filter validation
- alert rule evaluation logic
- deduplication behavior
- alert read/unread behavior

I. Documentation
Update docs to describe:
- watchlists
- saved filters
- alert rules
- temporary no-auth scope behavior
- how scheduled alert evaluation works

Non-goals for this phase:
- email alerts
- Discord/Slack alerts
- real push notifications
- multi-user auth
- permissions model

Coding standards:
- preserve architecture
- use strong typing
- keep schemas explicit
- avoid overly generic abstractions
- maintain backward compatibility

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 12 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 13 — Authentication and user accounts

```text
You are acting as a senior full-stack engineer inside my VS Code workspace.

We already have phases 1–12 implemented for the `eve-trader` project.

Your task now is to implement PHASE 13 only:
AUTHENTICATION AND USER ACCOUNTS

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make small, controlled edits.
- Keep the repository working at the end of this phase.
- Before making changes, show the planned file tree changes.
- Then make the changes.
- Then summarize what changed.
- Then give Docker validation commands.
- Then give a short checklist.
- Then stop and wait for approval.

Phase objective:
Introduce a proper user/account layer so that watchlists, saved filters, alerts, and future account-linked features can be scoped per user.

Requirements:

A. Auth strategy
Implement simple application authentication for the MVP:
- email + password login
- session or token-based auth
- secure password hashing
- protected API routes for user-scoped resources

Choose the simplest robust Docker-friendly implementation for the current stack.

B. Data model
Add or update database support for:
- users
- user_sessions or token support if needed
- ownership for watchlists, saved_filters, alert_rules, generated_alerts

C. Backend API
Add endpoints for:
- register
- login
- logout
- current user profile
- change password

D. Frontend
Add:
- login page
- register page
- protected dashboard behavior
- session persistence
- logout action

E. Data migration
Migrate the old default-scope watchlists/filters/alerts model safely.
Document the migration assumption clearly.

F. Security
- use proper password hashing
- avoid leaking sensitive information
- validate auth state properly
- add basic authorization checks on protected resources

G. Tests
Add tests for:
- register/login
- protected routes
- ownership checks
- invalid credentials
- session/token expiration logic if implemented

H. Documentation
Update docs for:
- auth flow
- env vars related to auth
- local Docker workflow for auth-enabled app

Non-goals:
- EVE SSO
- OAuth providers
- RBAC
- email verification
- password reset by email

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 13 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 14 — EVE SSO and character linking

```text
You are acting as a senior backend/platform engineer inside my VS Code workspace.

We already have phases 1–13 implemented for the `eve-trader` project.

Your task now is to implement PHASE 14 only:
EVE SSO AND CHARACTER LINKING

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make small, controlled edits.
- Keep the repository working.
- Show planned file tree changes before editing.
- Summarize changes after editing.
- Provide Docker validation commands and a checklist.
- Then stop and wait.

Phase objective:
Add EVE SSO login/linking so application users can connect one or more EVE characters.

Requirements:

A. EVE SSO
Implement EVE Online SSO integration:
- login initiation endpoint
- callback handling
- token exchange
- secure token storage strategy
- refresh token support if needed
- link one or more characters to one application user

B. Data model
Add support for:
- linked_eve_characters
- SSO token fields needed for future ESI private endpoints
- character metadata such as character_id, character_name, corporation if available

C. Backend
Add endpoints for:
- connect character
- list linked characters
- unlink character
- refresh token status where appropriate

D. Frontend
Add:
- connect EVE character UI
- linked characters list
- unlink action
- display of current linked character context if needed

E. Security
- store SSO tokens safely
- do not expose refresh tokens to frontend
- validate callback state
- handle re-linking cleanly

F. Docs
Update docs for:
- EVE developer app setup
- callback URLs
- required env vars
- local Docker workflow for SSO

Non-goals:
- character wallet ingestion yet
- asset ingestion yet
- player orders yet
- corp auth yet

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 14 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 15 — Character wallet, orders, and assets integration

```text
You are acting as a senior backend engineer inside my VS Code workspace.

We already have phases 1–14 implemented for the `eve-trader` project.

Your task now is to implement PHASE 15 only:
CHARACTER WALLET, ORDERS, AND ASSETS INTEGRATION

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make small, controlled edits.
- Preserve app stability.
- Show planned file tree changes first.
- Summarize changes after implementation.
- Provide validation commands and checklist.
- Then stop and wait.

Phase objective:
Use linked EVE characters to personalize trading analysis using authenticated ESI endpoints.

Requirements:

A. Character-scoped data
Add support for importing:
- wallet balance
- market orders
- selected assets relevant to trading
- skills if needed for later tax or order-slot calculations

B. Data model
Add or update schema for:
- character_wallet_snapshots
- character_market_orders
- character_assets
- optional skill snapshots if used

C. Backend services
Implement ingestion services for authenticated ESI endpoints using linked characters.

D. Personalization features
Use character data to support:
- available capital based on wallet
- visibility of current active orders
- optionally avoid recommending flips where the user already has similar open orders
- future-ready hooks for skill-based calculations

E. API
Add protected endpoints for:
- sync my wallet
- sync my orders
- sync my assets
- get my trading context summary

F. Frontend
Add a simple “My Character Data” area showing:
- linked characters
- wallet summary
- active order counts
- asset sync status

G. Worker
If worker exists, support optional scheduled sync for linked characters with clear config flags.

H. Tests
Add tests for:
- authenticated ingestion flow
- token refresh behavior if applicable
- data mapping into DB
- protected API behavior

I. Docs
Document:
- required ESI scopes
- sync behavior
- rate limiting considerations
- limitations of current personalization

Non-goals:
- corporation wallets/orders/assets
- advanced tax calculations yet
- autoposting orders
- market transaction history analytics

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 15 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 16 — Advanced analytics and scoring engine

```text
You are acting as a senior backend/product engineer inside my VS Code workspace.

We already have phases 1–15 implemented for the `eve-trader` project.

Your task now is to implement PHASE 16 only:
ADVANCED ANALYTICS AND SCORING ENGINE

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make small, controlled edits.
- Keep the repository working.
- Show file tree changes first.
- Summarize changes after implementation.
- Provide validation commands and checklist.
- Then stop and wait.

Phase objective:
Improve the usefulness of trade recommendations by adding stronger analytics and ranking logic.

Requirements:

A. New analytics
Add support for:
- spread history
- price trend over time
- turnover estimate
- competition score
- stale opportunity detection
- volatility score
- confidence score

B. Data model
Add whatever tables or derived storage are needed for:
- historical opportunity snapshots
- item-region analytics
- ranking metadata

C. Backend services
Implement analytics computation jobs that build on existing market snapshots and opportunities.

D. Opportunity model
Extend opportunity payloads to include the new analytics metrics.
Keep formulas explicit and configurable where reasonable.

E. API
Add endpoints or extend existing ones to expose:
- analytics-enhanced opportunities
- historical trend data for a selected item and route
- ranking explanation fields

F. Frontend
Add UI for:
- trend indicators
- score breakdown
- simple charts if already supported by the frontend stack
- “why this is a good trade” style explanation

G. Tests
Add tests for:
- scoring formulas
- stale detection
- trend computation
- serialization of analytics fields

H. Docs
Document:
- analytics formulas
- ranking interpretation
- limitations and assumptions

Non-goals:
- machine learning
- predictive AI modeling
- automated trading
- corporation analytics

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 16 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 17 — Notifications and delivery channels

```text
You are acting as a senior platform/full-stack engineer inside my VS Code workspace.

We already have phases 1–16 implemented for the `eve-trader` project.

Your task now is to implement PHASE 17 only:
NOTIFICATIONS AND DELIVERY CHANNELS

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make small, controlled edits.
- Keep the repository stable.
- Show file tree changes first.
- Summarize changes after implementation.
- Provide validation commands and checklist.
- Then stop and wait.

Phase objective:
Turn alert generation into real outbound notifications.

Requirements:

A. Notification channels
Implement support for at least:
- in-app notifications
- email notifications
- webhook notifications

Optional later channels should be easy to add.

B. Data model
Add support for:
- notification_channels
- notification_deliveries
- delivery status and retry tracking
- user notification preferences

C. Backend services
Implement:
- notification fanout
- delivery queueing or scheduled processing
- retry policy with backoff
- status tracking

D. Frontend
Add UI for:
- notification preferences
- webhook configuration if allowed
- notification history / delivery status

E. Worker
Use the worker to process pending deliveries.

F. Security
- validate webhook URLs carefully
- avoid leaking sensitive data in notifications
- document email/webhook setup clearly

G. Tests
Add tests for:
- delivery creation
- retry behavior
- preference filtering
- webhook payload generation

H. Docs
Document:
- SMTP setup if email is implemented
- webhook config
- retry behavior
- Docker env vars for notification setup

Non-goals:
- SMS
- mobile push
- Discord or Slack first-party integrations unless explicitly requested later

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 17 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 18 — Deployment hardening and production readiness

```text
You are acting as a senior DevOps/platform engineer inside my VS Code workspace.

We already have phases 1–17 implemented for the `eve-trader` project.

Your task now is to implement PHASE 18 only:
DEPLOYMENT HARDENING AND PRODUCTION READINESS

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make controlled edits.
- Keep development workflow intact.
- Show planned file tree changes first.
- Summarize changes after implementation.
- Provide validation commands and checklist.
- Then stop and wait.

Phase objective:
Prepare the project for reliable VPS or small-server deployment.

Requirements:

A. Docker hardening
- review and improve Dockerfiles
- reduce image size where practical
- improve layer caching
- run containers as non-root where sensible
- add healthchecks consistently
- improve compose structure for prod readiness

B. Environment handling
- clean `.env.example`
- document required vs optional vars
- support separate dev/prod compose patterns if helpful

C. Reverse proxy readiness
Prepare the app for running behind a reverse proxy and HTTPS termination.
Do not require Kubernetes.

D. Observability
Add:
- better structured logs
- basic metrics endpoint or simple operational visibility
- readiness/liveness conventions
- documented log strategy

E. Backups and safety
Document and support:
- postgres backup workflow
- restore workflow
- migration safety notes

F. Security
- tighten CORS configuration
- review secrets handling
- document production security basics

G. Tests and checks
Add or update checks for:
- container startup
- migration on clean database
- prod-like configuration sanity

H. Docs
Update deployment docs for:
- single VPS deployment
- Docker Compose production runbook
- backups
- upgrades
- rollback considerations

Non-goals:
- Kubernetes
- autoscaling
- cloud-provider-specific Terraform

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 18 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 19 — Billing, subscription gates, and commercial readiness

```text
You are acting as a senior product/full-stack engineer inside my VS Code workspace.

We already have phases 1–18 implemented for the `eve-trader` project.

Your task now is to implement PHASE 19 only:
BILLING, SUBSCRIPTION GATES, AND COMMERCIAL READINESS

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make small, controlled edits.
- Keep the app working.
- Show planned file tree changes first.
- Summarize changes after implementation.
- Provide validation commands and checklist.
- Then stop and wait.

Phase objective:
Prepare the product for monetization.

Requirements:

A. Plans and entitlements
Add support for:
- free tier
- paid tier
- feature entitlements
- limits such as saved filters, watchlists, alerts, linked characters, refresh frequency

B. Billing integration
Implement a clean billing abstraction and one payment provider integration suitable for web SaaS.
Keep this modular.

C. Data model
Add support for:
- subscriptions
- billing customers
- entitlements
- plan configuration
- billing events or webhook events

D. Backend
Add logic to:
- enforce feature gates
- surface entitlement status
- handle billing webhooks
- keep user access state consistent

E. Frontend
Add:
- pricing page
- account billing page
- upgrade prompts
- plan visibility in app

F. Tests
Add tests for:
- entitlement checks
- webhook handling
- plan transitions
- access enforcement

G. Docs
Document:
- billing env vars
- local test workflow
- webhook local setup
- feature gating model

Non-goals:
- full tax invoicing engine
- multi-tenant enterprise billing
- coupon engine unless simple and already natural

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 19 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# PHASE 20 — Final productization and launch readiness

```text
You are acting as a senior product engineer and launch architect inside my VS Code workspace.

We already have phases 1–19 implemented for the `eve-trader` project.

Your task now is to implement PHASE 20 only:
FINAL PRODUCTIZATION AND LAUNCH READINESS

Critical operating rules:
- Everything must continue to run in Docker only.
- All commands must be Docker-based.
- Make controlled edits.
- Preserve app stability.
- Show planned file tree changes first.
- Summarize changes after implementation.
- Provide validation commands and checklist.
- Then stop and wait.

Phase objective:
Take the application from “working software” to “launch-ready product”.

Requirements:

A. Product polish
- improve onboarding
- add empty states and first-run guidance
- improve error messages and recovery hints
- refine UX around core flows

B. Landing and marketing readiness
Add or improve:
- public landing page
- feature summary
- pricing visibility if billing exists
- call-to-action flow

C. Account onboarding
Add:
- first-run setup flow
- sample/demo mode if appropriate
- optional guided connection of EVE character and initial watchlist

D. Reliability review
- verify all background jobs
- review alert flows
- review feature gates
- review settings and migration safety

E. Analytics hooks
Prepare the app for product analytics and operational insights without overcomplicating the stack.

F. Documentation
Update:
- user guide
- admin guide
- deployment guide
- release checklist

G. Launch checklist support
Create a release checklist covering:
- migrations
- env vars
- billing
- notifications
- backups
- smoke tests

Non-goals:
- major architecture rewrites
- mobile app
- corporation management suite

Execution format:
1. Briefly restate the objective
2. Show planned file tree changes
3. Implement the changes
4. Summarize what changed
5. Give exact Docker commands to validate
6. Give a short validation checklist
7. Stop and wait

Now start with PHASE 20 only.
First show the planned file tree changes for this phase.
Then implement only what is needed for this phase.
Then stop.
```

---

# Recommended order

- PHASE 11 — live ESI integration
- PHASE 12 — watchlists / saved filters / alerts
- PHASE 13 — auth
- PHASE 14 — EVE SSO
- PHASE 15 — character wallet/orders/assets
- PHASE 16 — advanced analytics
- PHASE 17 — notifications
- PHASE 18 — deployment hardening
- PHASE 19 — billing
- PHASE 20 — final launch readiness
