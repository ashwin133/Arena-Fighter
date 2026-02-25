# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

Arena Fighter is a browser-playable top-down arena shooter with three services:
- **`backend/`** — FastAPI REST API (auth, run/lobby creation, score persistence)
- **`game_server/`** — Authoritative WebSocket game simulation (60 Hz tick, 20 Hz snapshot broadcast)
- **`client/`** — Vanilla JS + Canvas 2D client (no framework, no build step required for dev)
- **`nginx/`** — Reverse proxy: `/api` → backend:8000, `/ws` → game_server:8001, `/` → client

## Commands

### Backend (`cd backend`)
```bash
uv run poe deploy-local      # dev server on :8000 with reload
uv run poe unit-tests        # pytest tests/unit
uv run poe integration-tests # pytest tests/integration (requires running containers)
uv run poe validate          # ruff format + ruff check + pyrefly check + unit tests
uv run poe format            # ruff format
uv run poe lint              # ruff check
uv run poe type-check        # pyrefly check
```

### Game Server (`cd game_server`)
```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001  # dev server
uv run poe unit-tests        # pytest tests/unit
uv run poe integration-tests # pytest -m docker tests/integration (requires containers)
uv run poe validate          # ruff format + ruff check + pyrefly check + unit tests
uv run poe format / lint / type-check  # same as backend
```

### Client (`cd client`)
```bash
npm install          # also installs playwright browsers via postinstall
npm run test:unit    # vitest run
npm run test:e2e     # playwright test
npm run test         # both
npm run lint         # eslint .
```

### Full stack
```bash
docker compose up --build   # postgres:5432, backend:8000, game_server:8001, nginx:8080
```

### Running a single test
```bash
# Backend or game_server — pass pytest path directly
cd backend && python -m pytest tests/unit/test_auth.py::test_login -v
```

## Architecture

### Request flow
1. Client POSTs to `/api/auth/login` → receives `access_token` (JWT, ~60 min)
2. Client POSTs to `/api/runs` with a chosen `lobby_id` → receives `{run_id, ws_path, game_token}` (game_token is a short-lived JWT, ~60s)
3. Client opens WebSocket to `/ws`, sends `HELLO {run_id, token}` → server replies `WELCOME`
4. Client sends `INPUT {seq, move: {x,y}, fire}` at ~20 Hz; server broadcasts `SNAPSHOT` at 20 Hz
5. Game server POSTs score batches to backend `/api/scores/round` with `X-SERVICE-SECRET` header (async, non-blocking)

### Game server internals (`game_server/app/`)
- `main.py` — FastAPI app, WebSocket entry, `rooms: dict[str, GameRoom]`
- `game_objects/room.py` — `GameRoom` owns all subsystem state and connections
- `room/ticker.py` — fixed 60 Hz asyncio loop; calls player_system → projectile_system → bot_system → score_system → round_system → snapshots → broadcast
- `room/bot_system.py` — 4 difficulty levels; bots are first-class `Player` objects with `is_bot=True`
- `room/round_system.py` — phase machine: `waiting → active → round_end → countdown → reset`
- `room/snapshots.py` — constructs the `SNAPSHOT` message from `RoomState`
- `room/round_score_reporter.py` — fire-and-forget HTTP POST to backend, scheduled via `asyncio.create_task`
- `settings.py` — nested env config: `MOVEMENT__*`, `COMBAT__*`, `ROUND__*`; also `LOBBY_BOT_COUNTS` / `LOBBY_BOT_DIFFICULTIES`

### Backend internals (`backend/app/`)
- `routes/auth.py` — register, login, `/me`
- `routes/runs.py` — create run (returns game_token), list lobbies
- `routes/scores.py` — service-authenticated batch score write; user score history
- `db/models/` — `User`, `PlayerScore` (SQLAlchemy 2.0 async ORM)
- Migrations live in `backend/migrations/`; run via `alembic upgrade head` (done automatically in Dockerfile)

### Client internals (`client/`)
- No build step; plain ES modules served directly by nginx
- `app.js` — orchestration entry point
- `lib/ws.js` — WebSocket client; receives SNAPSHOTs
- `lib/render.js` — Canvas 2D draw loop (players, projectiles, arena)
- `lib/inputs.js` — keyboard → normalized `{x, y, fire}` intent

## Key conventions

- **Commit style**: `<area>: <brief description>` (e.g., `game_server: fix bot targeting`)
- **Python**: type hints everywhere, async I/O only, `uv` for dependency management
- **Never block the sim loop**: any HTTP or DB call from game_server must use `asyncio.create_task`
- **Validate/clamp all client inputs**; drop inputs exceeding ~120 msgs/sec
- **Client sends intent only** — no client-side authority over game state
- **No `# noqa` suppressions** without explicit approval
- **TDD**: write tests before marking a feature complete; all tests must pass before merging
- **CI order**: `ruff format` → `ruff check` → `pyrefly check` → `pytest`

## Agent-specific files

- `.ai_agents/understanding.md` — authoritative reference for protocol message schemas, simulation rules, DB schema
- `.ai_agents/coding_guidelines.md` — full coding rules (duplicated in summary above)
- `.ai_agents/task.md` — task log; **update with a timestamped entry after every meaningful change**
