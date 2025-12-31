# Arena Fighter — MVP (Top-down arena shooter)

Short description
-----------------
Arena Fighter is a small browser-playable top-down arena shooter. The MVP plans a separation of responsibilities:

- Frontend: Vite + TypeScript + Canvas 2D. Sends player inputs only.
- Backend API: FastAPI + SQLAlchemy + Alembic. Handles registration, login, run creation, and persistent results.
- Game server: Python (asyncio + FastAPI websocket route) — authoritative simulation (60 Hz) and snapshot broadcast (20–30 Hz).
- Postgres for persistence; Docker Compose used for local development scaffolding.

Important note about agent files
--------------------------------
This repository also contains machine-oriented onboarding files under `.ai_agents/`. Automated agents should read `agents.md` at the repository root first. Humans working on the project should prefer the human-oriented documentation in this `README.md` and `.ai_agents/understanding.md` for protocol and architecture details.

What’s in this repo (planned)
-----------------------------
- `backend/` — FastAPI REST API (auth, run creation, leaderboard endpoints)
- `game_server/` — authoritative game server (WebSocket interface, sim loop)
- `client/` — Vite + TypeScript + Canvas client
- `nginx/` — reverse proxy config for routing `/api`, `/ws`, and serving frontend
- `.ai_agents/` — agent onboarding, task log, coding guidelines (for automated agents)

Quickstart (developer notes)
---------------------------
Phase 0 (scaffold) will provide a `docker-compose.yml` that brings up Postgres, backend, game_server, and nginx. At the moment Phase 0 is pending — see `.ai_agents/task.md` for progress. When Phase 0 is implemented the dev workflow will be:

1. Create a `.env` file with required env vars (example variables):

```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/arena
JWT_SECRET=changeme
SERVICE_SECRET=service-secret
```

2. Start the development stack with Docker Compose (from repo root):

```bash
docker compose up --build
```

3. In development you can run the frontend with Vite (recommended for active UI work):

```bash
cd client
npm install
npm run dev
```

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
3. Phase 2: Game server WS handshake + dummy tick loop + snapshot messages.
4. Phase 3: Frontend login UI + play button + WS connection + basic rendering.
5. Phase 4: Real simulation: movement, bullets, obstacles, collisions.
6. Phase 5: Bot behaviors, win/lose, results persistence, leaderboards.

License & Attribution
---------------------
This project is an MVP scaffold. Choose a license and add it before wider distribution.

Contact / Questions
-------------------
If you want me to proceed with Phase 0 scaffold (create docker-compose, nginx config, and backend/game_server skeletons), reply "Proceed Phase 0" and I'll start implementing the files and updating `.ai_agents/task.md` in small, verifiable steps.
