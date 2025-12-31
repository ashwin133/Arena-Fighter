# DevOps & Local Development

Local dev (recommended)
- Use Docker Compose to run Postgres, backend, game_server, and nginx during development.
- Use Vite dev server for frontend during active UI development.

Environment variables
- DATABASE_URL, JWT_SECRET, SERVICE_SECRET, GAME_SERVER_HOST

Health checks
- Backend: /api/health
- Game server: /health

Build & deploy notes
- For production, build frontend (Vite) and serve `dist/` via nginx.
- Run Alembic migrations during deployment before starting the backend.
