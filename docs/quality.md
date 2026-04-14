# Quality Workflow

Phase 9 standardizes Docker-only quality checks for both apps.

## Backend

- Lint: `ruff check app tests`
- Format check: `ruff format --check app tests`
- Tests: `pytest`

## Frontend

- Lint: `npm run lint`
- Type-check: `npm run typecheck`
- Format check: `npm run format:check`
- Smoke test: `npm run smoke`

## Compose-first Commands

Run the combined workflows from the repository root:

```bash
make lint
make format-check
make backend-test
make frontend-smoke
make quality
```

`make smoke` now stays Docker-only and runs API plus frontend smoke coverage.