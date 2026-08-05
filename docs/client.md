# Client (Vite + React + TypeScript + Canvas)

Responsibilities
- Authenticate users while keeping the API access token in memory.
- Fetch available lobbies and score history, then request a short-lived game token.
- Validate API and WebSocket responses at runtime with Zod.
- Capture keyboard input and send normalized movement/fire intent at 30 Hz.
- Render authoritative snapshots on Canvas 2D with visual interpolation.
- Present connection recovery, live standings, round phases, and score archives.
- Generate an optional ambient soundtrack locally, with explicit user control.

Architecture
- `src/App.tsx` owns the welcome → lobby → match product flow.
- `src/api/client.ts` is the typed REST boundary.
- `src/protocol/` defines TypeScript contracts and runtime schemas.
- `src/game/GameSession.ts` owns WebSocket/input lifecycle.
- `src/game/GameStore.ts` bridges incoming snapshots to both React and Canvas.
- `src/game/renderer.ts` draws the arena at `requestAnimationFrame` cadence.
- `src/audio/` schedules the procedural score and owns Web Audio lifecycle.
- `src/screens/` and `src/styles/` provide the responsive application shell.

The renderer does not create authoritative state. It interpolates only between the
two latest server snapshots, while the HUD subscribes to immutable game state with
`useSyncExternalStore`.

The soundtrack is opt-in because browsers require a user gesture before audio can
start. It uses synthesized pads, bass, melody, drums, delay, and generated reverb
rather than an external media file. Ambient, rhythm, and lead buses smoothly change
level for welcome, lobby, and match scenes; playback pauses on hidden tabs and
releases the audio context on stop.

Development
```bash
cd client
npm ci
npm run dev
```

Vite runs at `http://localhost:5173` and proxies `/api` and `/ws` to local services.

Validation
```bash
npm run lint
npm run typecheck
npm run test:unit
npm run build
npm run test:e2e  # full stack required
```

Production
- `nginx/Dockerfile` builds the client in a pinned Node stage.
- Only `client/dist/` is copied into the final Nginx image.
- `/assets/` is immutable-cached; the HTML shell is not cached.
- `/client/` remains a compatibility route and falls back to the SPA shell.
