# Protocol (WS & REST summaries)

WebSocket messages (JSON)
Client -> Server
- HELLO: { "type":"hello", "run_id":"<uuid>", "token":"<game_jwt>" }
- INPUT: { "type":"input", "seq":123, "move":{"x":-1..1,"y":-1..1}, "fire":true|false }

Server -> Client
- WELCOME: { "type":"welcome", "your_id":"<string>", "tick_hz":60, "snapshot_hz":20, "combat":{...} }
- SNAPSHOT: { "type":"snapshot", "tick":12345, "you":{...}, "players":[{"id","x","y","gun_angle","score"}], "projectiles":[...], "combat":{...} }

REST highlights (MVP)
- POST /api/auth/register
- POST /api/auth/login -> { access_token }
- POST /api/runs -> { run_id, ws_path, game_token }
- POST /api/scores/round (service-auth via `X-SERVICE-SECRET`)
- GET /api/scores/history (auth)

Validation & security
- Server must validate and clamp all numeric fields and enforce rate-limits on INPUT messages.
- Client is responsible for mapping key presses to normalized input vectors before sending.
- Use short-lived `game_token` (exp ~60s) for WebSocket auth and `access_token` for REST API.

Planned messages/endpoints
- GAME_OVER and extended snapshot payloads (bots, bullets, events).
- POST /api/runs/{run_id}/join and /api/runs/{run_id}/complete.
