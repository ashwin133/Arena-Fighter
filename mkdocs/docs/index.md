# Arena Fighter

**Arena Fighter** is a browser-playable top-down arena shooter built with a modern service-oriented architecture.

Players register, log in, choose a lobby, and battle AI bots in real-time rounds through a responsive React interface and Canvas 2D arena.

## Architecture at a Glance

```mermaid
graph LR
    Browser["Browser Client<br/>(React + TypeScript + Canvas 2D)"]
    Nginx["Nginx<br/>:8080"]
    Backend["Backend API<br/>(FastAPI :8000)"]
    GameServer["Game Server<br/>(WebSocket :8001)"]
    Postgres[(PostgreSQL<br/>:5432)]

    Browser -->|"HTTP /api/*"| Nginx
    Browser -->|"WS /ws"| Nginx
    Nginx -->|proxy| Backend
    Nginx -->|proxy + upgrade| GameServer
    Backend --> Postgres
    GameServer -->|"POST /api/scores/round"| Backend
```

## Services

| Service | Technology | Purpose |
|---------|-----------|---------|
| **Backend** | FastAPI + SQLAlchemy | Auth, run/lobby creation, score persistence |
| **Game Server** | FastAPI WebSocket + asyncio | Authoritative 60Hz simulation, snapshot broadcast |
| **Client** | Vite + React + TypeScript + Canvas 2D | Product UI, input capture, snapshot rendering |
| **Nginx** | nginx:alpine | Reverse proxy routing |
| **PostgreSQL** | postgres:16-alpine | User accounts, score storage |

## Quick Links

- [Installation](getting-started/installation.md) — Get the stack running locally
- [Quickstart](getting-started/quickstart.md) — Register, login, and play
- [System Overview](architecture/system-overview.md) — How services interact
- [WebSocket Protocol](modules/game-server/api.md) — Message schemas
- [REST API](modules/backend/api.md) — HTTP endpoints
