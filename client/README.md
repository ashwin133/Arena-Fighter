# Client POC

This is a zero-build, static HTML/CSS/JS client used to validate the
end-to-end flow (auth -> run creation -> WebSocket) before moving to a
Vite + TypeScript UI.

## Run locally

1) Start the stack from the repo root:
   - `docker compose up --build`
2) Open the UI:
   - `http://localhost:8080/`

## Scripts

- Install deps: `npm install`
- Lint: `npm run lint`
- Unit tests: `npm run test:unit`
- E2E tests: `npm run test:e2e`

## Structure

- `index.html`: layout + static form markup.
- `styles.css`: visual system + layout styles.
- `app.js`: app flow (auth, run creation, websocket, input loop, render loop).
- `lib/`: small modules for DOM, UI, API, WS, inputs, rendering, and leaderboard shaping.

## Notes

- The client builds its websocket URL from the current host and the
  `ws_path` returned by `POST /api/runs`.
- The HUD now renders score data from snapshots (top 5 + current player) and can fetch persisted score history from `GET /api/scores/history`.
- For production we plan to move this into a Vite + TypeScript setup
  with stronger type safety and bundling.
- When running CI pipelines via `act`, we make use of the env variable that ACT sets as true, i.e. `ACT=true` so Playwright targets
  `http://host.docker.internal:8080` (the Docker host) instead of
  `localhost:8080` (the job container) 
  This is needed because act runs the ci jobs inside a docker container, and so localhost will point to the container ip instead of the host ip, thus we need to reference the docker host so the request is forwarded to the nginx server and can be routed correctly.
