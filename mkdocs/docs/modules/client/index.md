# Client

The client is a vanilla JavaScript browser application that captures player inputs, communicates with the game server via WebSocket, and renders the game state on a Canvas 2D element. It requires no build step.

## Responsibilities

- **Authentication UI**: Login/register forms
- **Lobby selection**: Fetch and display available lobbies
- **Input capture**: Keyboard events → normalized move/fire intent
- **WebSocket communication**: HELLO handshake, INPUT streaming
- **Rendering**: Canvas 2D drawing of players, projectiles, arena
- **UI overlays**: Leaderboard, round phase overlays, score history

## Key Files

| File | Purpose |
|------|---------|
| `app.js` | Main orchestration — state management, event handlers, render loop |
| `lib/ws.js` | WebSocket connection, HELLO sending, message parsing |
| `lib/api.js` | HTTP helpers (`getJson`, `postJson`) for REST API calls |
| `lib/inputs.js` | `computeMoveVector(keys)`, `computeFirePressed(keys)` |
| `lib/keyboard.js` | Key mapping, scroll prevention for gameplay keys |
| `lib/render.js` | Canvas 2D rendering (`renderFrame`, `resizeCanvas`) |
| `lib/ui.js` | DOM manipulation facade (`createUi`) |
| `lib/dom.js` | DOM element references (`initDom`) |
| `lib/leaderboard.js` | Leaderboard row construction |
| `lib/roundPhase.js` | Round overlay content builder |
| `lib/combatRenderConfig.js` | Apply combat sizing from server to render config |
| `lib/time.js` | Elapsed time formatting |
| `lib/config.js` | Client-side configuration constants |
| `lib/constants.js` | Message type constants |
| `lib/types.js` | JSDoc type definitions |
| `index.html` | HTML shell with canvas and UI elements |

## Quick Reference

```bash
cd client
npm install                # Install deps + Playwright browsers
npm run test:unit          # Vitest
npm run test:e2e           # Playwright (requires running stack)
npm run test               # Both
npm run lint               # ESLint
```
