# Project Understanding — .ai_agents/understanding.md

Last updated: 2026-08-04

Purpose
- Single-source onboarding for new agents. Update on every architectural or requirements change.

High-level goal (MVP)
- Browser-playable top-down arena shooter with login.
- Player registers/logs in via backend, clicks "Play" -> creates a run -> receives ws_path and short-lived game_token -> client builds WS URL and connects to authoritative game server over WebSocket and plays against 4 AI bots.
- Server simulates physics, bots, bullets, collisions; client captures key presses, sends normalized input intent, and renders snapshots.

Components
- `backend/` : FastAPI REST API (auth, run creation, run completion, leaderboards)
- `game_server/` : FastAPI websocket endpoint (authoritative sim, tick loop, snapshot broadcast)
- `client/` : Vite + React + strict TypeScript application with a Canvas 2D arena renderer
- `nginx/` : multi-stage client build and reverse proxy routing `/api`, `/ws`, and the compiled SPA
- postgres (docker-compose)

Auth & Tokens
- API auth: JWT access_token returned by POST /api/login.
- When user clicks Play: POST /api/runs (Authorization: Bearer <access_token>) -> backend creates run row, returns {run_id, ws_path, game_token}
- Game token: short-lived JWT (exp ~60s) with payload {sub:user_id, run_id}
- Client sends HELLO over WS: {type:"hello", run_id, token}
- Game server validates game_token locally using JWT_SECRET.

WS Protocol (JSON messages)
Client -> Server:
- HELLO: { "type":"hello", "run_id":"<uuid>", "token":"<game_jwt>" }
- INPUT: { "type":"input", "seq":123, "move":{"x":-1..1,"y":-1..1}, "fire":true|false }

Server -> Client:
- WELCOME: { "type":"welcome", "your_id":"<string>", "tick_hz":60, "snapshot_hz":20, "combat":{"player_radius":..,"gun_barrel_length":..,"projectile_radius":..} }
- SNAPSHOT: { "type":"snapshot", "tick":12345, "you":{...}, "bots":[...], "bullets":[...], "events":[...] }
- GAME_OVER: { "type":"game_over", "result":"win|lose", "stats":{...} }

Simulation Rules (MVP)
- Fixed timestep: 60 Hz simulation.
- Snapshot broadcast: 20–30 Hz (configurable).
- Entities: player (circle), 4 bots (circle), bullets (projectiles), rectangular static obstacles.
- Controls: WASD movement, mouse aim, fire click/space.
- Weapon: simple bullets with speed, damage.
- Scoring: on projectile hit, shooter gains +1 and target loses -1 (self-hit applies only the -1 penalty).
- Bots: four behaviors: rusher, strafe shooter, sniper, flanker (simple steering + LOS checks).
- Win condition: all bots dead. Lose: player dead.
- Server authoritative: client sends intent only (no raw key events); server validates/clamps and applies inputs, collision, hit detection, events.

Database schema (initial)
- users(id UUID PK, email TEXT UNIQUE, password_hash TEXT, created_at TIMESTAMP)
- runs(id UUID PK, user_id FK, started_at TIMESTAMP, ended_at TIMESTAMP, result TEXT, seed INT, difficulty TEXT)
- run_stats(run_id PK/FK, shots_fired INT, shots_hit INT, kills INT, damage_taken INT, duration_ms INT)

Endpoints (initial)
- POST /api/register
- POST /api/login -> { access_token }
- GET /api/me (auth)
- POST /api/runs (auth) -> { run_id, ws_path, game_token }
- POST /api/runs/{run_id}/complete (service-auth via SERVICE_SECRET header)
- GET /api/runs (auth)
- GET /api/leaderboard?period=daily|alltime

Inter-service security
- Game server authenticates service requests to the backend using the single shared `SERVICE_SECRET` value (sent in `X-SERVICE-SECRET`). The backend validates this header when runs are completed.
- Both backend and game server share `JWT_SECRET` for signing/validating short-lived game tokens.

Repository files of note
-+- `agents.md` (repo root) — top-level onboarding file intended for repo scanners and simple automated agents.
- `README.md` (repo root) — human-readable project overview and developer quickstart.

Dev & Runtime Info
- Ports (recommended): nginx 8080, backend 8000, game_server 8001, postgres 5432.
- docker-compose brings up services for local dev.
- Keep JWT_SECRET and SERVICE_SECRET set via environment in docker-compose (or .env for dev).

Agent responsibilities
- Always update .ai_agents/understanding.md when requirements or architecture evolve.
- Reference this file when designing endpoints, messages, or DB changes.

Open questions / places to clarify
- Snapshot payload size / delta compression (MVP: full snapshot JSON).
- Exact leaderboard aggregation keys (daily/alltime) — implement simple aggregation from runs initially.

Testing conventions (game_server)
--------------------------------
- Use `AsyncMock(spec=WebSocket)` for WebSocket test doubles.
- Reuse the `make_websocket` fixture in `game_server/tests/conftest.py` for consistent mocks.

Human players & mixed matches (added 2025-12-29)
--------------------------------------------
The system should support human players in addition to AI bots. Matches may be:

- Solo: a single human against N bots (current MVP flow).
- Match (mixed): one or more human players plus bots (or all-human matches) in the same run/room.

Design notes (MVP-safe)
- `POST /api/runs` may accept optional fields: `mode` ("solo" | "match") and `max_players` (int). Default remains `mode: "solo"` and `max_players: 1`.
- The backend issues the short-lived `game_token` for the run creator. Other authenticated users can join an existing run by calling `POST /api/runs/{run_id}/join` (auth required) and receive their own `game_token` for that run. This keeps token issuance server-side and auditable.
- `game_token` JWT payload: { sub: user_id, run_id, role: "player" , exp: <~60s> }
- Game server validates tokens locally (same `JWT_SECRET`) and allows multiple WebSocket connections associated with the same `run_id` (one per human player). The server enforces `max_players`.
- HELLO message stays the same: { type:"hello", run_id, token }. The server uses the token to identify which user is connecting and whether they're a human player.

API: run creation and join (concrete schemas)
-------------------------------------------
To keep server and client engineers aligned, these are recommended minimal request/response schemas for run creation and joining. Use JSON and standard HTTP semantics.

POST /api/runs (create run)
Request (auth: Bearer <access_token>):
{
	"mode": "solo" | "match",      // optional, default "solo"
	"max_players": 1,                // optional, default 1
	"difficulty": "easy" | "normal" | "hard", // optional
	"seed": 12345                    // optional deterministic seed
}

Response 201:
{
	"run_id": "<uuid>",
	"ws_path": "/ws",
	"game_token": "<jwt-for-creator>",
	"expires_in": 60,
	"mode": "solo",
	"max_players": 1
}

Note: The current MVP backend returns a fixed `run_id` to match the single in-memory room.

POST /api/runs/{run_id}/join (join by another human)
Request (auth: Bearer <access_token>):
{
	// no body required for basic join; backend verifies run exists and slot available
}

Response 200:
{
	"run_id": "<uuid>",
	"ws_path": "/ws",
	"game_token": "<jwt-for-joiner>",
	"expires_in": 60
}

Notes:
- Both endpoints require the API access token (JWT) in Authorization header.
- The backend should enforce `max_players` and return 409 Conflict if full.
- For private runs, include an access control field; MVP can treat all runs as public to simplify.

Game token (JWT) payload (example)
----------------------------------
Issue a short-lived JWT (exp ~60s) signed with `JWT_SECRET`. Minimal claims:
{
	"sub": "<user_id>",
	"run_id": "<uuid>",
	"role": "player" | "spectator",
	"iat": 1600000000,
	"exp": 1600000060
}

Service-auth and result posting
--------------------------------
- The game server must post run results to the backend when a run ends. Use a service secret header to authenticate these calls. Recommended header name: `X-SERVICE-SECRET`.
- POST /api/runs/{run_id}/complete (service-auth header required): backend validates `X-SERVICE-SECRET` value against env `SERVICE_SECRET` and persists results.

Snapshot: players and spectators
--------------------------------
- Add `players` to the snapshot payload so clients can render other human players. Include `id`, `x`, `y`, `hp`, and optional `name`/`color`.
- Support `role: spectator` in JWT so spectator clients can connect and receive snapshots (they send no INPUT messages).

Environment variables (reminder)
--------------------------------
- DATABASE_URL
- JWT_SECRET
- SERVICE_SECRET (used by game server when POSTing completion)
- GAME_SERVER_WS_PATH (optional; path returned by backend for WS connections, default `/ws`)
- GAME_SERVER_ENV_FILE (optional; game server runtime settings file path, default `.env`)
  - Nested settings in this file are strict (no partial nested merge): if overriding movement/combat nested values, all required fields in that nested section should be provided.

Backward-compatibility
----------------------
- Existing clients following the earlier simple HELLO / INPUT protocol will continue to work in solo mode. Match and join flows are additive.

WS / Snapshot changes
- Snapshots should include a `players` array in addition to `you` and `bots` so clients can render other human players:

	"players": [ {"id":"<user-id>", "x":.., "y":.., "hp":.., "is_you":false}, ... ]

- The `you` field remains as a convenience (your own player state). For spectators or extra clients, `you` may be absent.
- Player snapshots now include `gun_angle` and `score`, and snapshots include a `projectiles` array with `id`, `owner_id`, `x`, `y`.

Match lifecycle
- When a run is created with `mode: "match"`, the run stays in a "waiting" state until at least 1 player is connected and the run meets a minimal start condition (e.g., creator clicks Start or `max_players` reached, configurable). For MVP simplicity, the creator can start the match immediately and bots will fill remaining slots.
- The game server must manage multiple human inputs, apply rate-limiting per connection, and keep the authoritative sim deterministic.
- The game server treats websocket ownership as authoritative per `player_id`: if a new websocket connects for the same player, the previous socket is replaced/closed, and stale socket disconnects cannot unregister the active player session.

Result persistence
- On run completion, the game server posts results for the run via `POST /api/runs/{run_id}/complete`. The payload should include stats for each human player (shots_fired, shots_hit, kills, damage_taken, duration_ms) so the backend can persist per-user run stats and update leaderboards.

Combat spawn detail (2026-02-11)
- Projectiles now spawn from the gun tip, not player center.
- Spawn offset is controlled by combat config field `gun_barrel_length` (combined with `player_radius` and `gun_angle`).
- New projectiles do not move during their spawn tick; movement begins on the next simulation tick.
- The `WELCOME` websocket message now includes combat sizing (`player_radius`, `gun_barrel_length`, `projectile_radius`) so the client can render authoritative dimensions and avoid client/server size drift.
- Snapshots include the same combat sizing payload on every message, and the client re-applies it per snapshot to keep rendering aligned even when reconnect/cache timing causes stale handshake state.
- Projectile simulation applies a spawn freeze window for newly spawned projectiles based on `ceil(tick_hz / snapshot_hz)` so first visible snapshots keep bullets at muzzle origin before movement begins.

Security considerations
- Ensure `POST /api/runs/{run_id}/join` requires API auth and verifies the user has permissions to join that run (e.g., public vs private runs). For MVP, all authenticated users may join public runs.
- Game tokens remain short-lived and single-purpose.

Round Score Persistence + Live Leaderboard (added 2026-02-12)
-----------------------------------------------------------
- Projectile combat behavior now follows these rules:
  - On projectile collision, the shooter gains +1 and the hit player is penalized (`score -= 1`).
  - Self-hit is allowed, but does not award +1 (net effect is `-1` for that player).
  - Projectiles despawn on hit.
  - Projectiles no longer despawn at arena boundaries; they bounce off arena walls.
  - Projectile lifetime is bounded by new combat config `projectile_lifetime_seconds` (default 5.0s).
- Minute-round persistence:
  - At each round reset (`round.round_length_seconds`, default 60s), the game server captures all current player scores before reset.
  - The game server asynchronously posts batch scores to backend endpoint `POST /api/scores/round` using `X-SERVICE-SECRET`.
  - Reporting is fire-and-forget from the sim loop to avoid blocking tick progression.
- Backend score storage and APIs:
  - New DB table: `player_scores(id, user_id, run_id, score, recorded_at)`.
  - New service-ingest endpoint: `POST /api/scores/round` (requires exact `X-SERVICE-SECRET`).
  - New player endpoint: `GET /api/scores/history?limit=...` (auth required) returning historical saved scores.
- Client UI additions:
  - Live scoreboard now displays top 5 players by score plus current player if outside top 5.
  - A "Load Previous Scores" action fetches `/api/scores/history` and renders historical entries.

Round Indicator In Snapshot (added 2026-02-13)
----------------------------------------------
- Snapshots now include `round` so clients can detect minute reset boundaries explicitly (instead of inferring from score/state changes).
- `RoomState.round` starts at 1 and increments on each round reset; reset-to-empty returns it to 1.

Backend container migration behavior (added 2026-02-13)
-------------------------------------------------------
- Backend Docker startup now applies `alembic upgrade head` before launching Uvicorn so new schema tables (e.g. `player_scores`) are present in containerized deployments.

Lobby-Based Rooms + Round Lifecycle Overlay (added 2026-02-15)
------------------------------------------------------------
- Backend run creation now supports fixed lobby selection:
  - `GET /api/runs/lobbies` returns three static lobbies (`lobby-1`, `lobby-2`, `lobby-3`) with per-lobby `max_players`.
  - `POST /api/runs` accepts optional `lobby_id`; response now includes `lobby_id` and `max_players` (and `run_id` equals lobby id).
- Game server now hosts one `GameRoom` per lobby id and routes websocket connections by `run_id`/lobby id.
- Lobby capacity is enforced in `GameRoom.register`:
  - Reconnect for an existing player id is allowed.
  - New player joins are rejected when `max_players` is reached.
- Round lifecycle is now explicit via `RoundPhase`:
  - `waiting` (no active match), `active`, `round_end`, `countdown`.
  - Match simulation (player/projectile stepping + round timer) only runs during `active`.
  - A round starts only when at least one player is in the lobby.
- At active-round completion:
  - Score batch is emitted for persistence.
  - Round-end top-5 standings are captured and exposed in snapshots.
  - Server enters `round_end` (brief ack), then `countdown` (10s), then resets players/projectiles and starts next active round.
- Snapshot protocol now includes round lifecycle metadata (`phase`, `phase_remaining_seconds`, `last_completed_round`, `last_round_top_players`) plus lobby metadata (`lobby_id`, `max_players`).
- Welcome payload now includes `lobby_id` and `max_players`.
- Client now:
  - Loads and renders lobby options from `/api/runs/lobbies`.
  - Sends selected `lobby_id` in `/api/runs` create call.
  - Renders a round overlay for `round_end` and `countdown` with top-5 standings and countdown messaging.
  - Shows player count as `current/max` when max is known.

Bot Players + Per-Lobby Bot Tuning (added 2026-02-15)
----------------------------------------------------
- Game server rooms now support AI bot players represented by the same `Player` model with `is_bot=True`.
- Bots are managed by a new `BotSystem` and use difficulty profiles (`easy`, `medium`, `hard`) that tune movement scale, preferred distance, strafe strength, aim noise, and max fire distance.
- Bot targeting behavior:
  - selects nearest target (human or bot, excluding self),
  - keeps target alignment by repositioning while gun rotates continuously,
  - fires whenever cooldown allows and target is within a 10-degree alignment tolerance.
- Bot gun constraints:
  - bot guns rotate at the same configured constant speed as human players (`gun_rotation_speed_rad_per_sec`);
  - bots do not snap-turn their gun directly toward targets.
- Obstacles are not currently modeled for LOS; line-of-sight is always true for bot shooting decisions.
- Bot population is configurable per lobby via env vars in `game_server.env`:
  - `LOBBY_BOT_COUNTS` (e.g. `lobby-1:1,lobby-2:2,lobby-3:3`)
  - `LOBBY_BOT_DIFFICULTIES` (e.g. `lobby-1:easy,lobby-2:medium,lobby-3:hard`)
- Bot spawning rules:
  - bots spawn only when at least one human is present,
  - bot count is capped by remaining lobby capacity (`max_players - human_count`),
  - excess bots are pruned automatically.
- Capacity behavior for human joins:
  - if lobby is full and contains bots, one bot is evicted to admit a new human connection.
- Round lifecycle behavior updates:
  - rounds now start/countdown-resume only when at least one human player is present,
  - round score persistence excludes bots to avoid writing non-user ids to backend `player_scores`.

RL Training Reward Shaping (added 2026-06-01; updated 2026-06-02)
--------------------------------------------
- The RL training environment uses training-only reward shaping; production scoring and live gameplay scoring are unchanged.
- Score reward now mirrors score deltas directly:
  - landing a hit / score +1 gives reward `+1.0`,
  - getting hit / score -1 gives reward `-2.0` to penalize failing to dodge bullets more heavily than scoring rewards aggression.
- Boundary camping is discouraged with a configurable per-tick boundary penalty:
  - `boundary_penalty_scale` default `0.2`,
  - `boundary_zone_fraction` default `0.15`,
  - penalty scales linearly from `-boundary_penalty_scale` at an arena side/corner to `0.0` at the boundary-zone edge.
- The reward shaping does not change the observation vector shape, so checkpoint compatibility still depends only on the `max_opponents` / `max_projectiles` training settings.
- `training.train --opponent-model <checkpoint>` can use a frozen RL checkpoint as the opponent policy instead of heuristic bots. This supports self-play-style continuation where the learner warm-starts from the current checkpoint and the opponent is a frozen copy loaded from the same checkpoint at environment construction time.
- Projectile snapshots include `vx` and `vy` so live RL visualization receives the same projectile velocity features that `ArenaEnv` uses during headless training.
- `BotWorldView` now includes projectile snapshots, and `RLBotStrategy` consumes those projectile positions/velocities. This means frozen checkpoint opponents used by `training.train --opponent-model` see the same projectile observation slots as the learner instead of receiving zero-padded projectile features.
- `game_server/plans/rl-training-pipeline.md` includes current sequence diagrams for headless training, projectile-aware self-play, and live WebSocket visualization to keep the training dataflow reviewable.

Vite + React Client Architecture (added 2026-08-03)
----------------------------------------------------
- The former zero-build JavaScript proof-of-concept has been fully replaced; there
  is one production frontend under `client/src/`.
- Vite, React, and strict TypeScript own the welcome, authentication, lobby,
  personal score archive, match HUD, round overlay, and connection recovery flows.
- External HTTP and WebSocket data is checked at runtime with Zod before reaching
  application or rendering state. Compile-time protocol interfaces live alongside
  the runtime schemas in `client/src/protocol/`.
- `GameSession` is the single lifecycle owner for the current WebSocket and
  `InputController`. It ignores stale-socket callbacks, sends HELLO on open, begins
  30 Hz normalized INPUT messages only after WELCOME, and clears controls on blur,
  hidden-tab, disconnect, and unmount.
- `GameStore` holds immutable current UI state plus the previous/current snapshot
  pair. React subscribes through `useSyncExternalStore` for HUD changes, while the
  canvas requests a snapshot and effect time from `FrameSource` on each
  animation frame. `GameStore` implements this interface for live games and uses
  the browser timestamp for interpolation and effects. A replay source can
  supply its own time so pausing or seeking also controls hit feedback.
- Canvas rendering is high-DPI aware and consumes server-provided combat sizes. It
  draws the arena, players, rotating guns, labels, scan treatment, and velocity-based
  projectile trails; it never advances authoritative gameplay state.
- The API access token remains memory-only. Short-lived game tokens are used only
  for the HELLO handshake and are not persisted in browser storage.
- Local development runs through Vite on port 5173 with `/api` and `/ws` proxies.
  Production uses `nginx/Dockerfile`: Node builds `client/dist`, then only that
  output is copied into the Nginx runtime image. Hashed assets are immutable-cached
  and the HTML shell is non-cached with an SPA fallback for `/` and `/client/`.
- Client validation consists of ESLint, strict typecheck, Vitest/Testing Library,
  a production Vite build, and a real-stack Playwright flow through Nginx.

Procedural Client Soundtrack (added and recomposed 2026-08-04)
---------------------------------------------------------------
- The client includes an optional ambient score generated entirely with Web Audio;
  it has no copyrighted/downloaded track and introduces no runtime media request.
- `ArenaMusic` uses look-ahead scheduling for an original 92 BPM, eight-bar
  arrangement on a true sixteenth-note grid. It combines evolving pads, warm bass,
  arpeggios, a recurring lead phrase, kick/snare/hats, transition sweeps, and
  filtered noise texture.
- The signal path includes separate ambient/rhythm/lead buses, low-pass tone
  shaping, compression, dotted delay, and a stereo reverb impulse generated in
  memory; there is still no downloaded audio asset.
- `useArenaMusic` is owned by `App`, so one audio engine survives welcome/lobby/match
  screen changes. The current screen selects a scene mix, and the engine crossfades
  its three layer buses over 1.4 seconds without restarting. Each screen receives
  the same accessible header control.
- Playback is off by default and begins only from the explicit soundtrack button,
  satisfying browser autoplay policy and avoiding surprise audio.
- The engine suspends when the document is hidden, resumes when visible, fades on
  stop, and closes its `AudioContext` on stop or application unmount.

Hit response (2026-12-14)
-------------------------
- A hit stops velocity and blocks movement and firing for 2 seconds. Rotation
  and input updates continue. A 3-second cooldown starts at impact to prevent
  repeated freezes. Tune via COMBAT__HIT_FREEZE_SECONDS and COMBAT__HIT_COOLDOWN_SECONDS.
- Each round resets the timers and hit_count. Snapshots include frozen and
  hit_count for every player so simultaneous gains and losses still show hits.
  The first snapshot establishes a baseline. Impacts within one snapshot share
  a pulse. Everyone sees the flash and freeze ring. Only the affected client
  gets the vignette, shake, hit sound and vibration. Reduced motion skips shake.
- Frozen fighters pulse twice per second unless reduced motion is enabled.
  The local hit sound toggle controls both impact buzz and scoring ding.
  The scoring_hits counter confirms awarded points during trades. Older snapshots
  use score change plus hits received as a fallback.
- During freeze and amber recovery, repeat impacts change neither score.
  They consume the projectile and increment hit_count for feedback without
  restarting either timer. Scoring resumes when both timers expire.
- Player snapshots expose cooldown_seconds. Fighter labels stay unchanged on hit.
  A draining red ring indicates freeze and a dashed ring indicates recovery.
  Label placement prioritizes the local player. Reduced motion disables shake,
  pulse, expanding rings and vignette. Visual bursts are spaced by 400 ms per
  player, sound and vibration by 120 ms per local impact.
- Player snapshots include freeze_fraction, the fraction of the original freeze
  duration remaining. The red ring drains from full to empty as the timer runs.
  The local label stays YOU and the dashed amber recovery ring follows as before.
- client/tests/unit/renderer.test.ts records Canvas strokes from renderArena
  to check ring geometry, colors, dashes and unchanged labels across recovery.

Simulation foundations
- SimulationConfig holds common defaults. The live server resolves environment
  settings on top. TrainingConfig.simulation accepts explicit physics overrides.
  Projectile delay is COMBAT__PROJECTILE_SPAWN_FREEZE_TICKS, independent of
  broadcasting frequency.
- Player.apply_action normalizes movement for all controllers. GameRoom validates input ordering.
- GameState holds simulation data. RoomSession owns sockets, locking, input sequencing and lobby metadata.
- GameSimulation.step owns the synchronous tick order for rooms and training.
  RoomTicker consumes queued actions under the session lock and reports human
  scores after release. ArenaEnv computes reward and termination after stepping.

RL dependency
- The optional training group installs the rl-sandbox v0.5.0 release wheel
  directly. The training CI job exercises the installed trainer and checkpoints
  with ArenaEnv. Live server installs do not need PyTorch.
- The training CLI forwards evaluation settings to ReinforceTrainer. Gymnasium
  reset options carry EpisodeContext with zero-based training and evaluation
  indices. The final flag distinguishes two batches at the same training index.

Training snapshots
- ArenaEnv.snapshot() returns a detached visual frame using the existing player
  and projectile payloads. Consumers request it explicitly after reset or step.
  Training itself does not capture frames or depend on a renderer.
- Passing EpisodeRecorder to training.train.main installs RecordingWrapper.
  The wrapper forwards Gymnasium calls and captures only selected snapshots.
  EpisodeRecorder selects once per reset from EpisodeContext and owns the
  recording lifecycle, retaining N + 1 frames for N transitions.
  By default completed games stay in memory. CLI recording flags route
  each game to RecordingWriter under <output-dir>/runs/<run-id>. RecordingReader
  opens individual compressed archives independently of the checkpoint.
  Metrics are written when training returns. Without recording options the
  training path keeps the original environment.

- The local training.viewer_api serves run indexes, metrics and selected episodes from a trusted runs directory on loopback, independently of game sessions.

- The development entry point client/viewer.html uses the Vite proxy and the shared ArenaCanvas. Replay drives interpolation and hit history from recorded ticks. The viewer Playwright suite trains a fresh batch before starting its API.

- With --live, the viewer renews a two-second watch lease. LivePublisher checks it at up to 15 Hz before requesting a frame, atomically replacing live.json. The follow mode reads only completed archives.

- The viewer computes cumulative reward through the displayed frame and discounted return from that state onward. The dashboard uses every training metric and keeps periodic and final evaluation results distinct.

- With --diagnostics, the RL Sandbox on_decision callback sends a PolicyDecision to DecisionBuffer before each training and evaluation step. RecordingWrapper consumes it on every tick, checks the action and serializes only selected or live frames. The archive schema is unchanged.

- ArenaEnv applies an optional ArenaScenario after prepare_round and before tick zero is observed. Reset options can override the layout for one episode. EscapeCorner replaces match rewards and ends on hit or escape. The CLI stores both settings in the run manifest. Opponent slots can exceed the scenario bot count for checkpoint compatibility.

- BaseArenaEnv owns shared reset, tick, observation and snapshot logic. ArenaEnv retains matches and corner escape. DodgeEnv spawns aimed shots at reset and after fixed intervals, sampling angular noise once per launch. Fire commands are ignored in Dodge. The CLI uses a distinct Gymnasium registration and keeps the common combat checkpoint ID for transfer. See game_server/training/reinforcement-learning-curriculum.md for activities.

- The three drill presets share DodgeEnv. A decision may hold movement for several physics ticks. The environment discounts within a decision and the trainer discounts between decisions. Recordings keep per-tick rewards, the held decision and per-tick gamma. Normal matches and corner practice still advance one tick per action.

## Arena training batches and movement entropy

ArenaReinforceTrainer owns training, scheduling and batch updates. It uses the released RL Sandbox v0.5.0 network, return and loss helpers, greedy evaluation and checkpoint format. ArenaPolicy sums fire variants before measuring movement entropy. Recheck the inherited private helpers when upgrading the wheel.

Discount each game separately, normalize across the batch and average the per-game losses before one Adam step. Flush the last partial batch before final evaluation. Defaults are one episode and zero entropy bonus. Runs persist both settings in the manifest.

## Experiment records

The training experiment log lives in `game_server/training/experiments/README.md`. Experiment 001 uses a local 114-input duel environment. Its planner was retired to keep action selection learned. Production training and game behaviour are unchanged.

The experiment 001 chart follows only the lineage ending in the 70k duel. Earlier direct training and alternate comparison runs use separate evidence. The training reward changes at episode 30,001.

The RL experiment index lives in game_server/training/experiments/README.md. Copy template/ for each new numbered record and keep the ID stable. Group entries by training stage in the index. Each record pairs a decision with config.json, metrics.csv and available graphs and replays. See methodology.md for evaluation and handoff guidance.

## Agent Duel

The authenticated agent-duel lobby reserves a bot seat and admits one human. Each room owns its own DuelStrategy. The server loads the NumPy export from experiment 001, holds actions for six active ticks and shares action decoding with training. Checkpoint export instructions live in game_server/README.md. The standard round lasts 60 seconds and the trained clock feature saturates at 30 seconds.

BotSystem builds one immutable view per player each tick, including velocity. The duel policy uses only its own velocity. Network snapshots are unchanged.

REINFORCE 65K is the display name of bot-1 in agent-duel. Other rooms keep the usual bot labels.
