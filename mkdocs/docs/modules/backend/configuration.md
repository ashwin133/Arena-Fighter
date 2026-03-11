# Backend Configuration

All configuration is loaded from environment variables via Pydantic `BaseSettings`.

Defined in: `backend/app/settings/backend_config.py`

## Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `DATABASE_URL` | str | `sqlite+aiosqlite:///./arena.db` | Async SQLAlchemy connection string |
| `DB_ECHO` | bool | `true` | Echo SQL statements to logs |
| `LOG_LEVEL` | str | `INFO` | Python logging level |
| `JWT_SECRET` | str | `dev-secret-change-me` | Signing key for JWTs |
| `JWT_ALGORITHM` | str | `HS256` | JWT signing algorithm |
| `JWT_ID_FIELD` | str | `sub` | JWT claim field for user ID |
| `ACCESS_TOKEN_EXP_MINUTES` | int | `60` | Access token TTL in minutes |
| `GAME_TOKEN_EXP_SECONDS` | int | `60` | Game token TTL in seconds |
| `GAME_SERVER_WS_PATH` | str | `/ws` | WebSocket path returned to clients |
| `SERVICE_SECRET` | str | `dev-service-secret` | Shared secret for service-to-service auth |
| `DEFAULT_RUN_ID` | str | `lobby-1` | Default lobby when none specified |

## Docker Compose Values

In `docker-compose.yml`, the backend receives:

```yaml
environment:
  - DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/arena
  - GAME_SERVER_WS_PATH=/ws
  - SERVICE_SECRET=dev-service-secret
```

!!! warning
    Change `JWT_SECRET` and `SERVICE_SECRET` from their defaults in any non-local deployment.
