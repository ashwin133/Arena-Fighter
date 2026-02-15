# Arena Fighter — MVP (Top-down arena shooter)

Short description
-----------------
Arena Fighter is a small browser-playable top-down arena shooter. The MVP uses a separation of responsibilities:

- Frontend: Vite + TypeScript + Canvas 2D. Captures key presses and sends normalized input intent only.
- Backend API: FastAPI + SQLAlchemy + Alembic. Handles registration, login, and run creation.
- Game server: Python (asyncio + FastAPI websocket route) — authoritative simulation (60 Hz) and snapshot broadcast (20 Hz).
- Postgres for persistence; Docker Compose used for local development scaffolding.

Important note about agent files
--------------------------------
This repository also contains machine-oriented onboarding files under `.ai_agents/`. Automated agents should read `agents.md` at the repository root first. Humans working on the project should prefer the human-oriented documentation in this `README.md` and `.ai_agents/understanding.md` for protocol and architecture details.

What’s in this repo
-------------------
- `backend/` — FastAPI REST API (`/api/auth/*`, `/api/runs`, `/api/scores/*`, `/api/health`)
- `game_server/` — authoritative game server (WebSocket interface, sim loop)
- `client/` — static POC client now; Vite + TypeScript + Canvas client planned
- `nginx/` — reverse proxy config for routing `/api`, `/ws`, and serving frontend
- `.ai_agents/` — agent onboarding, task log, coding guidelines (for automated agents)

Quickstart (developer notes)
----------------------------
- Backend (dev):
  - `cd backend`
  - `uv run poe unit-tests`
  - `uv run poe deploy-local` (starts FastAPI on :8000 with reload)
  - Health: `GET /api/health`
- Game server (dev):
  - `cd game_server`
  - `uv run poe unit-tests`
  - `uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001`
  - Health: `GET /health`
- Docker: from repo root, build/run Postgres + backend + game_server + nginx via `docker compose up --build`.
- Integration tests:
  - Backend: `cd backend && uv run poe integration-tests` (requires running containers).
  - Game server: `cd game_server && uv run poe integration-tests` (requires running containers).

Docker Compose
--------------
- From repo root, you can build/run Postgres + backend + game_server + nginx via `docker compose up --build`.
- Ports: nginx 8080, backend 8000, game server 8001, Postgres 5432.

Where to read protocol & agent docs
----------------------------------
- For machine-readable onboarding: `agents.md` (repo root) — used by scanners and automated agents.
- For architecture, message schemas, and simulation rules (recommended for developers): `.ai_agents/understanding.md`.
- For coding rules, testing, and conventions: `.ai_agents/coding_guidelines.md`.
- For task progress and next steps: `.ai_agents/task.md`.

Contributing
------------
- Keep changes small and focused.
- Update `.ai_agents/task.md` with a timestamped entry after meaningful changes.
- Add tests for backend and game_server features (pytest).
- Never commit secrets or `.env` files.

Next steps (planned phases)
--------------------------
See `.ai_agents/task.md` for detailed task list. High-level phases:

1. Phase 0: Scaffold repo, docker-compose, nginx routing, health endpoints.
2. Phase 1: Backend auth + migrations + run creation endpoint.
3. Phase 2: Game server WS handshake + tick loop + snapshot messages.
4. Phase 3: Frontend login UI + play button + WS connection + basic rendering.
5. Phase 4: Real simulation: movement, bullets, obstacles, collisions.
6. Phase 5: Bot behaviors, win/lose, results persistence, leaderboards.
