# Backend (FastAPI)

Responsibilities
- User accounts: register, login, profile (JWT access_token).
- Run lifecycle: create runs, issue short-lived game tokens, list runs, and accept run completions.
- Persistence: store runs and run_stats in Postgres via SQLAlchemy/Alembic.
- Leaderboards: compute or aggregate top results (daily and alltime).

Key endpoints (MVP)
- POST /api/register  {email, password}
- POST /api/login     {email, password} -> {access_token}
- GET  /api/me        (auth) -> user info
- POST /api/runs      (auth) -> {run_id, ws_url, game_token}
- POST /api/runs/{run_id}/join (auth) -> {game_token}
- POST /api/runs/{run_id}/complete (service-auth) -> persists results

Important implementation notes
- Use Pydantic models for request/response validation.
- Use async SQLAlchemy engine (asyncpg) and Alembic for migrations.
- Produce signed JWTs for access_token and game_token (game_token short-lived; exp ~60s).
- Validate `X-SERVICE-SECRET` in run completion endpoint.

Environment & ports
- Recommended port: 8000
- Env variables: DATABASE_URL, JWT_SECRET, SERVICE_SECRET, GAME_SERVER_HOST
