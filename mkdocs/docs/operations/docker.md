# Docker

## Quick Start

```bash
docker compose up --build
```

This starts all services:

| Service | Port | URL |
|---------|------|-----|
| Nginx | 8080 | `http://localhost:8080` |
| Backend | 8000 | `http://localhost:8000` |
| Game Server | 8001 | `http://localhost:8001` |
| PostgreSQL | 5432 | — |
| Docs | 8085 | `http://localhost:8085` |

## Service Dependency Graph

```mermaid
graph TB
    Nginx["nginx :8080"]
    Backend["backend :8000"]
    GameServer["game_server :8001"]
    Postgres["postgres :5432"]
    Docs["docs :8085"]

    Nginx --> Backend
    Nginx --> GameServer
    Nginx --> Docs
    Backend --> Postgres
    GameServer -.->|score POST| Backend
```

## docker-compose.yml Structure

### PostgreSQL

- Image: `postgres:16-alpine`
- Credentials: `postgres:postgres` (dev only)
- Database: `arena`
- Volume: `pgdata` (persistent)

### Backend

- Build context: `./backend`
- Runs `alembic upgrade head` on startup
- Env: `DATABASE_URL`, `GAME_SERVER_WS_PATH`, `SERVICE_SECRET`

### Game Server

- Build context: `./game_server`
- Mounts `game_server.env` for runtime tuning
- Env: `GAME_SERVER_LOG_LEVEL`, `GAME_SERVER_ENV_FILE`

### Nginx

- Multi-stage build: Node compiles the client, then Nginx serves `dist/`
- The runtime image contains no source tree or Node toolchain
- Depends on backend, game_server, and docs because all three are configured upstreams

### Docs (MkDocs)

- Build context: `./mkdocs`
- Mounts `mkdocs/` directory for live reload
- Mounts `backend/` and `game_server/` read-only (for API reference)

## Rebuilding

```bash
# Rebuild all
docker compose up --build

# Rebuild single service
docker compose up --build backend

# Detached mode
docker compose up --build -d

# Stop all
docker compose down

# Stop and remove volumes
docker compose down -v
```

## Runtime Tuning

Game server settings can be changed without rebuilding:

1. Edit `game_server/game_server.env`
2. Restart the container: `docker compose restart game_server`

## Volumes

| Volume | Purpose |
|--------|---------|
| `pgdata` | PostgreSQL data persistence |
| `./game_server/game_server.env` | Game server config (bind mount) |
