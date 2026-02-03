# Client (Vite + TypeScript + Canvas)

Responsibilities
- Authenticate users and manage API access_token in memory.
- Request runs and receive `ws_path` + `game_token` from backend.
- Capture key presses locally, build the ws:// or wss:// URL from the current host, open WebSocket, send HELLO, then send INPUT intent (move) to the game server.
- Render authoritative snapshots using Canvas 2D with interpolation for smoothness.

POC web client (static)
- Source: `client/` (plain HTML/CSS/JS, no build step).
- Motivation: keep a zero-build, easy-to-run UI for early gameplay testing and API/WS debugging before introducing the Vite + TypeScript toolchain.
- Served by nginx at `/` (and `/client/` for compatibility).
- Start backend + game_server + nginx, then open `http://localhost:8080/`.

Automated tests (client)
- Install Node deps: `cd client && npm install`
- Playwright browsers (auto-installed via `postinstall`): `npx playwright install`
- Unit tests (Vitest): `npm run test:unit`
- E2E tests (Playwright): `npm run test:e2e`
  - Requires backend + game_server running.
  - Optional base URL override: `POC_BASE_URL=http://localhost:8080`

Architecture & code organization (suggested)
- `src/main.ts` — app entry, auth bootstrap.
- `src/api.ts` — HTTP helpers for auth and runs.
- `src/ws.ts` — websocket wrapper and message handlers.
- `src/input.ts` — keyboard/mouse -> normalized inputs.
- `src/simStore.ts` — store latest snapshots and history for interpolation.
- `src/renderer.ts` — Canvas rendering code.

Client-side rules
- Keep inputs small and validated (clamp [-1,1]).
- Send inputs at a reasonable rate (30–60Hz) with a seq number.
- Use snapshots from server as authoritative; only smooth visually.

Planned
- Aim/fire inputs and richer snapshot payloads (bots, bullets, events).
