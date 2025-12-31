# System Architecture

This document provides a concise, high-level overview of the Arena Fighter system. It is intended for developers who want a single-page view of responsibilities, interfaces, and how the modules fit together.

Core modules
- backend — REST API (FastAPI) that handles auth, run creation, persistence, and leaderboards.
- game_server — authoritative, real-time simulation using asyncio + WebSockets. Simulates players, bots, bullets, and broadcasts snapshots.
- client — browser app (Vite + TypeScript + Canvas) that sends inputs and renders server snapshots.
- database — Postgres for storing users, runs, and run_stats.
- nginx (proxy) — reverse proxy that routes /api -> backend, /ws -> game_server, and serves frontend build files.

Communication patterns
- Client ↔ Backend: HTTP (REST) for auth and run lifecycle. Backend returns short-lived JWT `game_token` used only for WS handshake.
- Client ↔ Game Server: WebSocket for HELLO, INPUT messages and server SNAPSHOT/GAME_OVER messages. JSON messages for MVP.
- Game Server → Backend: HTTP POST to `/api/runs/{run_id}/complete` with `X-SERVICE-SECRET` header to persist results.

Key design rules
- Server authoritative: the game server is the single source of truth for simulation and events.
- Tokens: API access_token for user auth; short-lived game_token (~60s) for WebSocket connects.
- Fixed simulation tick: 60 Hz; snapshot broadcast 20–30 Hz.
- Never block the sim loop with DB/HTTP; post results asynchronously.

Where to find module details
- See module docs in `docs/` for per-component design and implementation notes.
