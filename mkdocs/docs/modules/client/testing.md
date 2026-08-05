# Client Testing

## Validation Gate

```bash
cd client
npm ci
npm run lint
npm run typecheck
npm run test:unit
npm run build
```

## Unit and Component Tests

Vitest runs in jsdom with Testing Library matchers. The suite covers movement and
fire intent, leaderboard shaping, phase/elapsed presentation, runtime protocol
validation, authoritative combat render sizing, and the welcome-screen interaction.

Configuration: `vite.config.ts`

Setup: `tests/setup.ts`

Tests: `tests/unit/**/*.test.{ts,tsx}`

## End-to-End Test

Playwright exercises the deployed app through Nginx against the real backend and
game server: it registers a unique pilot, reaches lobby selection, deploys, receives
a live WebSocket state, and verifies the arena Canvas and run telemetry.

```bash
docker compose up --build -d
cd client
npm run test:e2e
```

Configuration: `playwright.config.ts`

Test: `tests/e2e/client.spec.ts`

Optional target: `CLIENT_BASE_URL=http://localhost:8080`
