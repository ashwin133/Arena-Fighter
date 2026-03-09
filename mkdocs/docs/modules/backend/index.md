# Backend

The backend is a FastAPI REST API that handles user authentication, lobby management, and score persistence. It uses PostgreSQL via async SQLAlchemy and Alembic for migrations.

## Responsibilities

- **User accounts**: Registration, login, JWT access token issuance
- **Lobby management**: Static lobby definitions, run creation with game token issuance
- **Score persistence**: Service-authenticated round score ingestion from game server
- **Score history**: User-facing score retrieval endpoint
- **Database migrations**: Alembic migrations run at container startup

## Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | FastAPI app, router registration, lifespan hooks |
| `app/routes/auth.py` | `/api/auth/*` endpoints (register, login, me) |
| `app/routes/runs.py` | `/api/runs` endpoints (create run, list lobbies) |
| `app/routes/scores.py` | `/api/scores/*` endpoints (round ingest, history) |
| `app/routes/health.py` | `/api/health` endpoint |
| `app/auth/encrypter.py` | Password hashing (bcrypt), JWT creation |
| `app/auth/user_authenticators.py` | User lookup, credential validation, current_user dependency |
| `app/auth/schemas.py` | Pydantic schemas for auth request/response |
| `app/db/models/user.py` | `User` SQLAlchemy model |
| `app/db/models/player_score.py` | `PlayerScore` SQLAlchemy model |
| `app/db/setup_db.py` | Async engine, session factory, Base |
| `app/settings/backend_config.py` | `Settings` Pydantic BaseSettings |

## Quick Reference

```bash
cd backend
uv run poe deploy-local      # Dev server on :8000
uv run poe unit-tests         # Run unit tests
uv run poe validate           # Format + lint + type check + tests
```

## Further Reading

- [Architecture](architecture.md) — Internal structure and layers
- [Data Models](data-models.md) — Database schema and ER diagram
- [API Reference](api.md) — All REST endpoints with schemas
- [Services](services.md) — Auth logic, JWT handling, score ingestion
- [Configuration](configuration.md) — Environment variables
- [Testing](testing.md) — Test patterns and fixtures
