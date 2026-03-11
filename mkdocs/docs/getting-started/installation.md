# Installation

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- [uv](https://docs.astral.sh/uv/) (for Python service development)
- [Node.js](https://nodejs.org/) 18+ (for client development)

## Full Stack (Docker Compose)

The fastest way to run everything:

```bash
git clone <repo-url>
cd arena-fighter
docker compose up --build
```

This starts:

| Service | URL |
|---------|-----|
| Game (via nginx) | `http://localhost:8080` |
| Backend (direct) | `http://localhost:8000` |
| Game Server (direct) | `http://localhost:8001` |
| Docs | `http://localhost:8085` |

Open `http://localhost:8080` in your browser to play.

## Per-Service Development

For active development, run services individually with hot reload.

### Backend

```bash
cd backend
uv sync                           # Install dependencies
uv run poe deploy-local           # Start on :8000 with reload
```

Requires a running PostgreSQL. Use Docker for the database:

```bash
docker compose up -d postgres
```

### Game Server

```bash
cd game_server
uv sync                           # Install dependencies
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

### Client

No build step required. The client is served as static files by nginx. For development, you can:

1. Run the full Docker stack and edit files in `client/` — nginx serves them directly
2. Open `client/index.html` locally (some features require the backend/game server)

For tests:

```bash
cd client
npm install                       # Install deps + Playwright browsers
npm run test:unit                 # Vitest unit tests
npm run test:e2e                  # Playwright E2E (requires running stack)
```

## Verify Installation

After `docker compose up --build`, check service health:

```bash
curl http://localhost:8000/api/health
# {"status":"ok"}

curl http://localhost:8001/health
# {"status":"ok","service":"game_server"}
```

Then open `http://localhost:8080` and register an account to start playing.
