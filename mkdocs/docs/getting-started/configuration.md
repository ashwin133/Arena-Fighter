# Configuration

Arena Fighter is configured entirely through environment variables. No configuration files need to be edited for basic usage.

## Quick Tuning

The most commonly adjusted settings are in `game_server/game_server.env`:

```bash
# Round duration (seconds)
ROUND__ROUND_LENGTH_SECONDS=60.0

# Bot configuration
LOBBY_BOT_COUNTS=lobby-1:1,lobby-2:2,lobby-3:3
LOBBY_BOT_DIFFICULTIES=lobby-1:easy,lobby-2:medium,lobby-3:hard

# Arena size
ARENA__WIDTH=2000.0
ARENA__HEIGHT=2000.0

# Combat tuning
COMBAT__FIRE_COOLDOWN_SECONDS=0.5
COMBAT__PROJECTILE_SPEED=800.0
COMBAT__PROJECTILE_LIFETIME_SECONDS=5.0
```

After editing, restart the game server:

```bash
docker compose restart game_server
```

## Configuration by Service

### Backend

Set in `docker-compose.yml` `environment` section or a `.env` file.

Key settings:

| Variable | Purpose | Default |
|----------|---------|---------|
| `DATABASE_URL` | Database connection | `sqlite+aiosqlite:///./arena.db` |
| `JWT_SECRET` | Token signing key | `dev-secret-change-me` |
| `SERVICE_SECRET` | Service auth | `dev-service-secret` |
| `ACCESS_TOKEN_EXP_MINUTES` | Login token TTL | `60` |
| `GAME_TOKEN_EXP_SECONDS` | Game token TTL | `60` |

### Game Server

Set in `game_server/game_server.env` (mounted by Docker Compose).

Uses nested delimiter `__` for grouped settings:

```bash
MOVEMENT__PLAYER_SPEED=1000.0     # Player acceleration
COMBAT__GUN_ROTATION_SPEED_RAD_PER_SEC=0.628  # Gun turn rate
ROUND__COUNTDOWN_SECONDS=10.0     # Pre-round countdown
```

### Client

The client uses same-origin `/api` and `/ws` routes in production. Vite's local
proxy targets are defined in `client/vite.config.ts`. Authoritative arena and combat
dimensions arrive in WELCOME/SNAPSHOT messages; the browser does not duplicate
server tuning. Playwright accepts `CLIENT_BASE_URL` as an optional test target.

## Full Reference

See [Environment Variables](../operations/environment-variables.md) for the complete table of all variables across all services.
