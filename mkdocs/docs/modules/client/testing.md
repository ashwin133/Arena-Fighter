# Client Testing

## Running Tests

```bash
cd client

npm install                # Install deps + Playwright browsers (via postinstall)
npm run test:unit          # Vitest unit tests
npm run test:e2e           # Playwright E2E tests
npm run test               # Both unit + E2E
npm run lint               # ESLint
```

## Unit Tests (Vitest)

Unit tests are located alongside source files or in a `tests/` directory. They test pure functions in isolation:

- Input vector computation
- Leaderboard row building
- Time formatting
- WebSocket URL resolution
- Keyboard key mapping

Configuration: `vitest.config.js`

## E2E Tests (Playwright)

End-to-end tests verify the full client experience in a real browser:

- Page loads and renders
- Login/register flow
- WebSocket connection and snapshot rendering

Configuration: `playwright.config.js`

**Prerequisites**: The full stack must be running (`docker compose up --build`).

**Base URL override**: `POC_BASE_URL=http://localhost:8080`

## Test Files

| File | Type | Tests |
|------|------|-------|
| `tests/e2e/client.spec.js` | E2E | Full client flow in browser |
| Unit test files | Unit | Pure function tests |
