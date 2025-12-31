# Coding Guidelines — .ai_agents/coding_guidelines.md

Purpose
- Provide concise, actionable rules for contributors and agents.
- Keep consistency across backend, game server, and client.

General
- Keep changes small and atomic. One concern per PR/commit.
- Use clear commit messages: "<area>: <brief description>" (e.g., "backend: add /api/health").
- Update .ai_agents/understanding.md and .ai_agents/task.md for every task change.

Backend (FastAPI + SQLAlchemy + Alembic)
- Python 3.13+, use type hints everywhere.
- Prefer async endpoints when they do I/O. Avoid blocking calls in request handlers.
- Use SQLAlchemy 2.0 ORM with async engine for DB work.
- Use Alembic for migrations; migrations live in backend/migrations.
- Tests: pytest + httpx AsyncClient.
- Env vars: DATABASE_URL, JWT_SECRET, SERVICE_SECRET, GAME_WS_HOST, etc.
- Keep JWT_SECRET and SERVICE_SECRET out of repo. Use docker-compose.env or secure secrets manager in prod.

Game Server (Authoritative)
- Asyncio + websockets (FastAPI websocket route OK).
- Fixed simulation tick: 60 Hz. Use asyncio loop with strict timestep.
- Snapshot broadcast: configurable (default 20 Hz).
- Validate and clamp all client inputs; drop out-of-range.
- Never block the sim loop on DB/HTTP: schedule run-complete POST in background task.
- Rate-limit client INPUTs (e.g., ignore >120 msgs/sec).
- Use JSON messages per protocol in .ai_agents/understanding.md.
- Game token (JWT) validation must be local using same JWT_SECRET.

Frontend (Vite + TypeScript + Canvas)
- Keep client-side authority minimal: send inputs only.
- Store access_token in memory (not localStorage) per MVP.
- Render using Canvas 2D. Keep assets minimal.
- Provide dev instructions in README.

Docker / Deployment
- docker-compose for dev: postgres, backend, game_server, nginx, optional client.
- Nginx should route:
  - /api -> backend
  - /ws  -> game_server (with upgrade headers)
  - /    -> frontend (optional)
- Use SERVICE_SECRET header for run completion endpoint.

Security & Secrets
- Do not log secrets.
- JWT tokens: access_token for API auth; short-lived game_token (~60s) for WS connect.
- Use HTTPS & secure cookies in production (dev may be plain HTTP).

Testing
- Each feature gets at least one unit/integration test.
- Backend: register/login, create run endpoints.
- Game server: deterministic sim tick unit test (collision / movement).
- Run tests with pytest; CI should run tests and linters.

Documentation
- Update README with run instructions, ports, and env variables.
- Keep .ai_agents/understanding.md authoritative for architecture.
