# game_server/

Authoritative game server (WebSocket) for Arena Fighter.

Run locally (dev)
```bash
# install deps
uv pip install --system -e . pytest ruff pyrefly

# run server
GAME_SERVER_LOG_LEVEL=DEBUG uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Endpoints
- `GET /health` — health check.
- `WS /ws` — WebSocket handshake (expects HELLO with `run_id` + `game_token`).

Current behavior
- Single in-memory room; the backend currently returns a fixed `run_id` to match it.
- JWT subject claim: the game token user id is read from `JWT_ID_FIELD` (default `sub`); this must match the backend's token claim name.

Tests
- `uv run poe unit-tests`
- `uv run poe integration-tests` (requires running backend + postgres + game_server)
- `uv run poe type-check`
- `uv run poe lint`

Docker
- Build: `docker build -t arena-game-server .`
- Run: `docker run --rm -p 8001:8001 arena-game-server`

Runtime tuning without rebuild
- The compose setup mounts `game_server/game_server.env` into the container and sets `GAME_SERVER_ENV_FILE=/app/game_server.env`.
- Edit `game_server/game_server.env` to tune movement/combat/round values.
- Score persistence reporting is configured here as well (`SERVICE_SECRET`, `BACKEND_BASE_URL`).
- Nested config overrides are strict: if you set a nested section (`MOVEMENT__*`, `COMBAT__*`), define all required keys for that section in the env file.
- Apply changes with container restart only (no image rebuild):
  - `docker compose restart game_server`
