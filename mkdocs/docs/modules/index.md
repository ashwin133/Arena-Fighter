# Modules

Arena Fighter is composed of four modules, each in its own top-level directory.

```mermaid
graph TB
    subgraph "User-Facing"
        Client["client/<br/>React + TypeScript + Canvas 2D"]
    end

    subgraph "Infrastructure"
        Nginx["nginx/<br/>Reverse Proxy"]
    end

    subgraph "Application Services"
        Backend["backend/<br/>FastAPI REST API"]
        GameServer["game_server/<br/>WebSocket Simulation"]
    end

    subgraph "Data"
        Postgres[("PostgreSQL")]
    end

    Client -->|HTTP| Nginx
    Client -->|WS| Nginx
    Nginx --> Backend
    Nginx --> GameServer
    Backend --> Postgres
    GameServer -->|score POST| Backend
```

## Module Summary

| Module | Language | Framework | Purpose |
|--------|----------|-----------|---------|
| [Backend](backend/index.md) | Python 3.13 | FastAPI + SQLAlchemy | Auth, lobbies, score persistence |
| [Game Server](game-server/index.md) | Python 3.13 | FastAPI WebSocket + asyncio | Authoritative simulation |
| [Client](client/index.md) | TypeScript | Vite + React + Canvas 2D | Product UI, input capture + rendering |
| [Nginx](nginx/index.md) | — | nginx:alpine | Reverse proxy + static serving |
