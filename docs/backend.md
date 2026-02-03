# Backend (FastAPI)

Responsibilities
- User accounts: register, login, profile (JWT access_token).
- Run lifecycle: create runs and issue short-lived game tokens.
- Persistence: store users in Postgres via SQLAlchemy/Alembic (runs/results planned).
- Leaderboards: planned.

Key endpoints (MVP)
- POST /api/auth/register  {email, password}
- POST /api/auth/login     {email, password} -> {access_token}
- GET  /api/auth/me        (auth) -> user info
- POST /api/runs           (auth) -> {run_id, ws_path, game_token}
- GET  /db/url             -> {database_driver}

Important implementation notes
- Use Pydantic models for request/response validation.
- Use async SQLAlchemy engine (asyncpg) and Alembic for migrations.
- Produce signed JWTs for access_token and game_token (game_token short-lived; exp ~60s).
- `/api/runs` currently returns a fixed `run_id` to match the single in-memory room.

Environment & ports
- Recommended port: 8000
- Env variables: DATABASE_URL, JWT_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_EXP_MINUTES,
  GAME_TOKEN_EXP_SECONDS, GAME_SERVER_WS_PATH, DB_ECHO
