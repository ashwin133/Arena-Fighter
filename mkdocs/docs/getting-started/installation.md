# Installation

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- [uv](https://docs.astral.sh/uv/) (for Python service development)
- [Node.js](https://nodejs.org/) 20.20+ (for client development)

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

The production client is built into the Nginx image. For hot-reload development,
start the backend and game server, then run Vite:

```bash
cd client
npm ci
npm run dev                       # http://localhost:5173
npm run lint
npm run typecheck
npm run test:unit
npm run build
```

Install Playwright's Chromium once with `npx playwright install chromium` before
running `npm run test:e2e` against the Docker stack.

## Verify Installation

After `docker compose up --build`, check service health:

```bash
curl http://localhost:8000/api/health
# {"status":"ok"}

curl http://localhost:8001/health
# {"status":"ok","service":"game_server"}
```

Then open `http://localhost:8080` and register an account to start playing.
