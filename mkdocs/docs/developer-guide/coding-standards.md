# Coding Standards

## General Rules

- Keep changes small and atomic — one concern per PR/commit
- Favor simplicity over unnecessary abstraction
- No `# noqa` suppressions without explicit approval
- Fail fast: surface errors clearly rather than suppressing them
- Place all imports at the top of files

## Python (Backend + Game Server)

### Style

- **Python 3.13+** required
- Type hints everywhere (public functions, data models)
- Async I/O only — never block with synchronous calls
- Use Pydantic models for request/response validation
- Use `uv` for dependency management

### Tooling

Run in this order (CI pipeline):

1. `ruff format` — Auto-format
2. `ruff check` — Lint
3. `pyrefly check` — Static type checking
4. `pytest` — Tests

```bash
# Run the full pipeline
uv run poe validate
```

### Testing

- **TDD**: Write tests before marking a feature complete
- All tests must pass before merging
- Use `pytest` with async fixtures
- Game server: use `AsyncMock(spec=WebSocket)` for WebSocket mocks
- Keep tests deterministic — no real time delays

## TypeScript (Client)

### Style

- Strict TypeScript with no `any` at external boundaries
- React for product UI; Canvas 2D for the high-frequency game renderer
- Runtime validation for HTTP and WebSocket payloads
- Keep client-side authority minimal: send inputs only
- Store `access_token` in memory only (not localStorage)

### Tooling

- `eslint` for linting
- `vitest` for unit tests
- `playwright` for E2E tests

```bash
npm run lint
npm run typecheck
npm run test:unit
npm run build
```

## Commit Style

Format: `<area>: <brief description>`

Examples:

- `backend: add /api/health endpoint`
- `game_server: fix bot targeting nearest player`
- `client: render round countdown overlay`
- `docs: update WebSocket protocol reference`

## Docker / Deployment

- Use `docker compose` for local dev
- Nginx routes: `/api` → backend, `/ws` → game_server, `/` → client
- Never commit secrets or `.env` files
- Use `SERVICE_SECRET` header for service-to-service auth

## Security

- Never log secrets
- JWT tokens: access_token for API, game_token for WS
- Always validate and clamp client inputs server-side
- Rate-limit client messages (~120/sec max)
