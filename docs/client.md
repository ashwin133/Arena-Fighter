# Client (Vite + TypeScript + Canvas)

Responsibilities
- Authenticate users and manage API access_token in memory.
- Request runs and receive `ws_url` + `game_token` from backend.
- Open WebSocket, send HELLO, then send INPUT messages (move) to the game server.
- Render authoritative snapshots using Canvas 2D with interpolation for smoothness.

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
