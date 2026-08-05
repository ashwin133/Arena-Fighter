# Client

The client is a Vite, React, and strict TypeScript application. It uses React for
the product interface and Canvas 2D for the high-frequency arena renderer.

## Responsibilities

- **Authentication**: Register/login with an in-memory access token
- **Lobby terminal**: Arena selection, deployment, and personal score archive
- **Input capture**: Keyboard state to normalized move/fire intent at 30 Hz
- **Live session**: Validated HELLO, INPUT, WELCOME, and SNAPSHOT messages
- **Rendering**: Interpolated authoritative snapshots on a high-DPI Canvas
- **Match UI**: Telemetry, live leaderboard, round overlays, and reconnect paths
- **Soundtrack**: User-controlled procedural Web Audio score with no media download

## Key Files

| File | Purpose |
|------|---------|
| `src/App.tsx` | Welcome → lobby → match orchestration |
| `src/api/client.ts` | Typed HTTP client and API errors |
| `src/audio/` | Procedural music engine and React lifecycle hook |
| `src/protocol/schemas.ts` | Zod validation for external payloads |
| `src/game/GameSession.ts` | WebSocket and input lifecycle owner |
| `src/game/GameStore.ts` | Immutable external game-state store |
| `src/game/renderer.ts` | Canvas renderer and snapshot interpolation |
| `src/components/ArenaCanvas.tsx` | Canvas lifecycle bridge |
| `src/screens/` | Product-level React views |
| `src/styles/global.css` | Responsive visual system |

## Quick Reference

```bash
cd client
npm ci
npm run dev            # Vite on :5173
npm run lint
npm run typecheck
npm run test:unit
npm run build
npm run test:e2e       # requires the full stack
```

Use Node `20.20.0`, as recorded in `client/.nvmrc`.
