# Arena Fighter Client

The browser client is a Vite, React, and strict TypeScript application. React owns
authentication, lobby selection, HUDs, connection feedback, and round overlays.
The live arena stays on Canvas 2D so the render loop can run independently of React
at the browser refresh rate. An opt-in, screen-responsive procedural soundtrack is
generated locally through the Web Audio API, without a downloaded or streamed
music asset.

## Local development

Use Node `20.20.0` (recorded in `.nvmrc`), then:

```bash
npm ci
npm run dev
```

Vite serves `http://localhost:5173` and proxies `/api` to the backend on port 8000
and `/ws` to the game server on port 8001. Start those services separately or run
them with Docker Compose.

For the production experience, run `docker compose up --build` from the repository
root and open `http://localhost:8080`.

## Commands

```bash
npm run lint          # ESLint
npm run typecheck     # strict TypeScript project build
npm run test:unit     # Vitest + Testing Library
npm run test:e2e      # Playwright; requires the full stack
npm run build         # typecheck and emit the production Vite bundle
npm run preview       # preview the built bundle locally
```

Set `CLIENT_BASE_URL` to override the Playwright target. When running through
`act`, the test configuration targets `http://host.docker.internal:8080`.

## Structure

- `src/api/` — typed HTTP boundary and readable API errors.
- `src/audio/` — procedural score engine and React audio lifecycle.
- `src/protocol/` — shared client protocol types plus Zod runtime validation.
- `src/game/` — WebSocket lifecycle, input controller, external game store, and renderer.
- `src/screens/` — welcome, lobby, and match-level React views.
- `src/components/` — Canvas and shared UI components.
- `src/domain/` — pure presentation, leaderboard, and input logic.
- `src/styles/` — responsive visual system and motion/accessibility rules.
- `tests/unit/` and `tests/e2e/` — focused logic/component tests and the real-stack flow.

## Runtime model

The API access token remains in memory. `GameSession` validates every WebSocket
message, feeds immutable snapshots into `GameStore`, and sends normalized inputs at
30 Hz. React subscribes to low-frequency game state with `useSyncExternalStore`;
`ArenaCanvas` reads the same store from `requestAnimationFrame` and interpolates
between authoritative snapshots without re-rendering the component tree every frame.

Music is deliberately user-initiated to respect browser autoplay policy. Once
enabled it continues across screen changes, suspends while the tab is hidden, and
closes its audio context when switched off or when the application unmounts. Its
ambient, rhythm, and lead layers crossfade from a spacious welcome mix into a
fuller match arrangement without restarting the composition.
