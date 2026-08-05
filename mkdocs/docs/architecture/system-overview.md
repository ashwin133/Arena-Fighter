# System Overview

Arena Fighter is composed of five services orchestrated via Docker Compose.

## Service Topology

```mermaid
graph TB
    subgraph "Browser"
        Client["Client<br/>React + TypeScript + Canvas 2D"]
    end

    subgraph "Docker Compose Network"
        Nginx["Nginx :80<br/>(exposed :8080)"]
        Backend["Backend :8000<br/>FastAPI REST API"]
        GameServer["Game Server :8001<br/>FastAPI WebSocket"]
        Postgres[("PostgreSQL :5432")]
    end

    Client -->|"HTTP: /api/*"| Nginx
    Client -->|"WS: /ws"| Nginx
    Nginx -->|"proxy_pass"| Backend
    Nginx -->|"proxy_pass + Upgrade"| GameServer
    Backend -->|"async SQLAlchemy"| Postgres
    GameServer -->|"HTTP POST<br/>X-SERVICE-SECRET"| Backend
    Nginx -->|"static files"| Client
```

## Service Responsibilities

### Backend (FastAPI)

- **User authentication**: Registration, login, JWT access token issuance
- **Lobby management**: Static lobby definitions, run creation with game token
- **Score persistence**: Service-authenticated round score ingestion, user score history
- **Database migrations**: Alembic migrations run at container startup

### Game Server (WebSocket)

- **Authoritative simulation**: 60 Hz fixed-timestep physics loop
- **Snapshot broadcast**: 20 Hz state broadcasts to all connected clients
- **Bot AI**: Per-lobby bot strategies with configurable difficulty
- **Round lifecycle**: Phase machine (waiting, active, round_end, countdown)
- **Score reporting**: Fire-and-forget HTTP POST to backend at round end

### Client (Vite + React + TypeScript)

- **Product UI**: Authentication, lobby selection, score archive, HUD, and recovery states
- **Input capture**: Keyboard to normalized `{x, y, fire}` intent vectors
- **Validated communication**: Typed REST calls and runtime-checked WebSocket messages
- **Canvas rendering**: Interpolated players, projectiles, and arena effects
- **Production build**: Hashed Vite assets compiled in the Nginx image

### Nginx (Reverse Proxy)

| Route | Target | Notes |
|-------|--------|-------|
| `/api/*` | `backend:8000` | REST API proxy |
| `/ws` | `game_server:8001/ws` | WebSocket upgrade |
| `/` | Static files | Client HTML/JS/CSS |
| `/docs/` | `docs:8085` | MkDocs documentation |

### PostgreSQL

- **Users table**: id, email, password_hash, created_at
- **Player scores table**: id, user_id (FK), run_id, score, recorded_at

## Communication Patterns

```mermaid
sequenceDiagram
    participant C as Client
    participant N as Nginx
    participant B as Backend
    participant G as Game Server
    participant DB as PostgreSQL

    Note over C,DB: Authentication
    C->>N: POST /api/auth/login
    N->>B: proxy
    B->>DB: SELECT user
    DB-->>B: user row
    B-->>N: {access_token}
    N-->>C: {access_token}

    Note over C,DB: Run Creation
    C->>N: POST /api/runs (Bearer token)
    N->>B: proxy
    B-->>N: {run_id, ws_path, game_token}
    N-->>C: {run_id, ws_path, game_token}

    Note over C,DB: Game Session
    C->>N: WS /ws
    N->>G: WS upgrade
    C->>G: HELLO {run_id, token}
    G-->>C: WELCOME {your_id, lobby_id, ...}
    loop Every ~50ms
        C->>G: INPUT {seq, move, fire}
    end
    loop Every ~50ms
        G-->>C: SNAPSHOT {tick, players, projectiles, ...}
    end

    Note over C,DB: Score Persistence
    G->>B: POST /api/scores/round (X-SERVICE-SECRET)
    B->>DB: INSERT player_scores
```

## Port Mapping

| Service | Internal Port | External Port |
|---------|--------------|---------------|
| Nginx | 80 | 8080 |
| Backend | 8000 | 8000 |
| Game Server | 8001 | 8001 |
| PostgreSQL | 5432 | 5432 |
| Docs (MkDocs) | 8085 | 8085 |
