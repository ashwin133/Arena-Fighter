# Environment Variables

Master reference for all environment variables across all services.

## Backend

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./arena.db` | Async database connection string |
| `DB_ECHO` | `true` | Echo SQL to logs |
| `LOG_LEVEL` | `INFO` | Logging level |
| `JWT_SECRET` | `dev-secret-change-me` | JWT signing key (shared with game server) |
| `JWT_ALGORITHM` | `HS256` | JWT algorithm |
| `JWT_ID_FIELD` | `sub` | JWT claim for user ID |
| `ACCESS_TOKEN_EXP_MINUTES` | `60` | Access token TTL |
| `GAME_TOKEN_EXP_SECONDS` | `60` | Game token TTL |
| `GAME_SERVER_WS_PATH` | `/ws` | WebSocket path returned to clients |
| `SERVICE_SECRET` | `dev-service-secret` | Service-to-service auth secret |
| `DEFAULT_RUN_ID` | `lobby-1` | Default lobby when none specified |

## Game Server

### Top-Level

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_SECRET` | `dev-secret-change-me` | JWT signing key (shared with backend) |
| `JWT_ALGORITHM` | `HS256` | JWT algorithm |
| `JWT_ID_FIELD` | `sub` | JWT claim for user ID |
| `SERVICE_SECRET` | `dev-service-secret` | For score POST to backend |
| `BACKEND_BASE_URL` | `http://backend:8000` | Backend API base URL |
| `TICK_HZ` | `60` | Simulation tick rate |
| `SNAPSHOT_HZ` | `20` | Snapshot broadcast rate |
| `STATE_LOG_INTERVAL_SECONDS` | `5.0` | State debug log interval (0 to disable) |
| `CLIENT_HANDSHAKE_TIMEOUT_SECONDS` | `5.0` | HELLO message timeout |
| `DEFAULT_RUN_ID` | `lobby-1` | Default lobby |
| `GAME_SERVER_LOG_LEVEL` | `INFO` | Logging level |
| `GAME_SERVER_ENV_FILE` | `.env` | Path to env file |

### Arena (`ARENA__*`)

| Variable | Default | Description |
|----------|---------|-------------|
| `ARENA__WIDTH` | `2000.0` | Arena width |
| `ARENA__HEIGHT` | `2000.0` | Arena height |

### Movement (`MOVEMENT__*`)

| Variable | Default | Description |
|----------|---------|-------------|
| `MOVEMENT__PLAYER_SPEED` | `1000.0` | Acceleration scale |
| `MOVEMENT__AIR_RESISTANCE` | `0.4` | Drag coefficient |

### Combat (`COMBAT__*`)

| Variable | Default | Description |
|----------|---------|-------------|
| `COMBAT__GUN_ROTATION_SPEED_RAD_PER_SEC` | `0.628` | Gun turn rate (π/5) |
| `COMBAT__FIRE_COOLDOWN_SECONDS` | `0.5` | Min time between shots |
| `COMBAT__PROJECTILE_SPEED` | `800.0` | Bullet velocity |
| `COMBAT__PROJECTILE_RADIUS` | `20.0` | Bullet collision radius |
| `COMBAT__PROJECTILE_SPAWN_FREEZE_TICKS` | `3` | Ticks before a new projectile moves |
| `COMBAT__PROJECTILE_LIFETIME_SECONDS` | `5.0` | Max bullet lifetime |
| `COMBAT__PLAYER_RADIUS` | `30.0` | Player collision radius |
| `COMBAT__GUN_BARREL_LENGTH` | `60.0` | Gun barrel offset |

### Round (`ROUND__*`)

| Variable | Default | Description |
|----------|---------|-------------|
| `ROUND__ROUND_LENGTH_SECONDS` | `60.0` | Active round duration |
| `ROUND__ROUND_END_ACK_SECONDS` | `3.0` | Results display duration |
| `ROUND__COUNTDOWN_SECONDS` | `10.0` | Pre-round countdown |

### Bots

| Variable | Default | Description |
|----------|---------|-------------|
| `LOBBY_BOT_COUNTS` | `lobby-1:1,lobby-2:2,lobby-3:3` | Bots per lobby |
| `LOBBY_BOT_DIFFICULTIES` | `lobby-1:easy,lobby-2:medium,lobby-3:hard` | Difficulty per lobby |

## Docker Compose

| Variable | Service | Value |
|----------|---------|-------|
| `POSTGRES_USER` | postgres | `postgres` |
| `POSTGRES_PASSWORD` | postgres | `postgres` |
| `POSTGRES_DB` | postgres | `arena` |

!!! warning "Production"
    All default secrets (`JWT_SECRET`, `SERVICE_SECRET`, `POSTGRES_PASSWORD`) must be changed in any non-local deployment. Never commit real secrets to the repository.
