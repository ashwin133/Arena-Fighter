# DevOps & Local Development

Local dev (recommended)
- Use Docker Compose to run Postgres, backend, and game_server during development.
- Use Vite dev server for frontend during active UI development.

Docker Compose
- From repo root: `docker compose up --build` (backend:8000, game_server:8001, postgres:5432).

Environment variables
- DATABASE_URL, JWT_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_EXP_MINUTES,
  GAME_TOKEN_EXP_SECONDS, GAME_SERVER_WS_PATH, SERVICE_SECRET

Health checks
- Backend: /api/health
- Game server: /health

Build & deploy notes
- For production, build frontend (Vite) and serve `dist/` via nginx.
- Run Alembic migrations during deployment before starting the backend.
