# Database (Postgres)

Schema overview (initial)
- `users` (id UUID PK, email UNIQUE, password_hash, created_at)
- `runs` (id UUID PK, user_id FK, started_at, ended_at, result, seed, difficulty)
- `run_stats` (run_id PK/FK, shots_fired, shots_hit, kills, damage_taken, duration_ms)

Migration & access
- Use Alembic for migrations. Keep `backend/migrations` under source control.
- Use asyncpg driver via SQLAlchemy async engine for non-blocking DB access from FastAPI.

Performance notes
- Index on `runs.user_id`, and on `runs.started_at` for leaderboard queries.
- Consider materialized daily summaries if leaderboard queries become expensive.
