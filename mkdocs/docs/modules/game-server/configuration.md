# Game Server Configuration

Configuration is loaded from environment variables via Pydantic `BaseSettings` with nested delimiter `__`.

Defined in: `game_server/app/settings.py`

## Top-Level Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `JWT_SECRET` | str | `dev-secret-change-me` | Shared JWT signing key |
| `JWT_ALGORITHM` | str | `HS256` | JWT algorithm |
| `JWT_ID_FIELD` | str | `sub` | JWT claim for user ID |
| `SERVICE_SECRET` | str | `dev-service-secret` | For score reporting to backend |
| `BACKEND_BASE_URL` | str | `http://backend:8000` | Backend API base URL |
| `TICK_HZ` | int | `60` | Simulation tick rate |
| `SNAPSHOT_HZ` | int | `20` | Snapshot broadcast rate |
| `STATE_LOG_INTERVAL_SECONDS` | float | `5.0` | State debug log interval |
| `CLIENT_HANDSHAKE_TIMEOUT_SECONDS` | float | `5.0` | Max wait for HELLO message |
| `DEFAULT_RUN_ID` | str | `lobby-1` | Default lobby identifier |

## Arena Settings (`ARENA__*`)

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `ARENA__WIDTH` | float | `2000.0` | Arena width in game units |
| `ARENA__HEIGHT` | float | `2000.0` | Arena height in game units |

## Movement Settings (`MOVEMENT__*`)

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `MOVEMENT__PLAYER_SPEED` | float | `1000.0` | Acceleration scale |
| `MOVEMENT__AIR_RESISTANCE` | float | `0.4` | Drag coefficient per second |

## Combat Settings (`COMBAT__*`)

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `COMBAT__GUN_ROTATION_SPEED_RAD_PER_SEC` | float | `π/5 ≈ 0.628` | Gun turn rate |
| `COMBAT__FIRE_COOLDOWN_SECONDS` | float | `1.0` | Minimum time between shots |
| `COMBAT__PROJECTILE_SPEED` | float | `800.0` | Bullet velocity |
| `COMBAT__PROJECTILE_RADIUS` | float | `20.0` | Bullet collision radius |
| `COMBAT__PROJECTILE_SPAWN_FREEZE_TICKS` | int | `3` | Ticks before a new projectile moves |
| `COMBAT__PROJECTILE_LIFETIME_SECONDS` | float | `5.0` | Max bullet lifetime |
| `COMBAT__PLAYER_RADIUS` | float | `30.0` | Player collision radius |
| `COMBAT__GUN_BARREL_LENGTH` | float | `60.0` | Gun barrel offset from center |

## Round Settings (`ROUND__*`)

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `ROUND__ROUND_LENGTH_SECONDS` | float | `60.0` | Active round duration |
| `ROUND__ROUND_END_ACK_SECONDS` | float | `3.0` | Round-end display duration |
| `ROUND__COUNTDOWN_SECONDS` | float | `10.0` | Countdown before next round |

## Bot Configuration

Bot settings are flat (not nested):

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `LOBBY_BOT_COUNTS` | str | `lobby-1:1,lobby-2:2,lobby-3:3` | Bots per lobby (CSV) |
| `LOBBY_BOT_DIFFICULTIES` | str | `lobby-1:easy,lobby-2:medium,lobby-3:hard` | Difficulty per lobby (CSV) |

### Format

```
LOBBY_BOT_COUNTS=lobby-1:1,lobby-2:2,lobby-3:3
LOBBY_BOT_DIFFICULTIES=lobby-1:easy,lobby-2:medium,lobby-3:hard
```

Supported difficulties: `easy`, `medium`, `hard`

## Environment File

The game server loads settings from an env file specified by `GAME_SERVER_ENV_FILE` (default: `.env`). In Docker Compose, this is mounted as `/app/game_server.env`:

```yaml
volumes:
  - ./game_server/game_server.env:/app/game_server.env:ro
environment:
  - GAME_SERVER_ENV_FILE=/app/game_server.env
```

!!! tip
    Edit `game_server/game_server.env` and recreate the container — no image rebuild needed.
