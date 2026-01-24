# Game Server (Authoritative)

Responsibilities
- Run authoritative simulation at a fixed timestep (60 Hz).
- Accept client connections via WebSocket and validate short-lived `game_token`.
- Receive INPUT messages, simulate physics, bots and bullets, and broadcast SNAPSHOT messages.
- Post run results to backend `/api/runs/{run_id}/complete` using `X-SERVICE-SECRET`.

Core technical points
- Use asyncio for concurrency and use a deterministic tick loop.
- Maintain per-run rooms (in-memory state) keyed by `run_id`.
- Do not block the tick loop — schedule I/O (HTTP post-run) in background tasks.

Protocol & timing
- Simulation tick: 60 Hz fixed timestep.
- Snapshot broadcast: configurable ~20–30 Hz.
- Messages: HELLO (handshake), INPUT (client intent), WELCOME, SNAPSHOT, GAME_OVER.

Bot behaviors & AI
- Keep bots simple: rusher, strafe shooter, sniper, flanker — steering and LOS checks.
- Decision timers and cooldowns control firing and movement changes.

Scaling note
- Rooms are stateful. For production, either use sticky sessions or shard runs across instances.
- We should design this to scale later (room sharding, matchmaking, and state handoff).
  For now, keep it simple: a single in-memory room where connected players can move around.
