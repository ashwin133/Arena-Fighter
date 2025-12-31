# Protocol (WS & REST summaries)

WebSocket messages (JSON)
Client -> Server
- HELLO: { "type":"hello", "run_id":"<uuid>", "token":"<game_jwt>" }
- INPUT: { "type":"input", "seq":123, "move":{"x":-1..1,"y":-1..1}, "aim":{"x":-1..1,"y":-1..1}, "fire":true|false }

Server -> Client
- WELCOME: { "type":"welcome", "your_id":"<string>", "tick_hz":60, "snapshot_hz":20 }
- SNAPSHOT: { "type":"snapshot", "tick":12345, "you":{...}, "bots":[...], "bullets":[...], "events":[...] }
- GAME_OVER: { "type":"game_over", "result":"win|lose", "stats":{...} }

REST highlights (MVP)
- POST /api/register
- POST /api/login -> { access_token }
- POST /api/runs -> { run_id, ws_url, game_token }
- POST /api/runs/{run_id}/join -> { game_token }
- POST /api/runs/{run_id}/complete (service-auth)

Validation & security
- Server must validate and clamp all numeric fields and enforce rate-limits on INPUT messages.
- Use short-lived `game_token` (exp ~60s) for WebSocket auth and `access_token` for REST API.
