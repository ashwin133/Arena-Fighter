# Testing

## Test Suites Overview

| Suite | Framework | Location | Command |
|-------|-----------|----------|---------|
| Backend unit | pytest | `backend/tests/unit/` | `cd backend && uv run poe unit-tests` |
| Backend integration | pytest | `backend/tests/integration/` | `cd backend && uv run poe integration-tests` |
| Game server unit | pytest | `game_server/tests/unit/` | `cd game_server && uv run poe unit-tests` |
| Game server integration | pytest | `game_server/tests/integration/` | `cd game_server && uv run poe integration-tests` |
| Client unit | Vitest | `client/tests/` | `cd client && npm run test:unit` |
| Client E2E | Playwright | `client/tests/e2e/` | `cd client && npm run test:e2e` |

## Running All Tests

### Per-Service Validation

The `validate` task runs the full CI pipeline for a service:

```bash
# Backend
cd backend && uv run poe validate
# Runs: ruff format → ruff check → pyrefly check → pytest unit tests

# Game Server
cd game_server && uv run poe validate
# Same pipeline

# Client
cd client && npm run lint && npm run typecheck && npm run test:unit && npm run build
```

### Single Test

```bash
# Python (backend or game_server)
cd game_server && python -m pytest tests/unit/room/test_bot_system.py::test_sync_bots -v

# TypeScript
cd client && npx vitest run --reporter verbose tests/unit/inputs.test.ts
```

## CI Pipeline Order

For both Python services:

1. **`ruff format`** — Auto-format (fails if changes needed)
2. **`ruff check`** — Lint rules
3. **`pyrefly check`** — Static type checking
4. **`pytest`** — Unit tests

## Integration Test Prerequisites

Integration tests require the Docker stack running:

```bash
docker compose up --build -d
cd backend && uv run poe integration-tests
cd game_server && uv run poe integration-tests
```

Client E2E tests also require the full stack:

```bash
docker compose up --build -d
cd client && npm run test:e2e
```

## Testing Principles

- **TDD**: Write tests before implementing features
- **Determinism**: No real time delays in unit tests; use fixed `dt` values
- **Isolation**: Each subsystem is testable independently
- **Mocking**: Use `AsyncMock(spec=WebSocket)` for WebSocket tests
- **Coverage**: Every feature must have tests before merging
