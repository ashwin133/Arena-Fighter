# Architectural Decision Records

## ADR-001: Client-Authoritative Intent Only (Server Authority)

**Status**: Accepted

**Context**: In multiplayer games, the question of who controls game state is fundamental. Client-authoritative models are simpler but vulnerable to cheating.

**Decision**: The game server is the single source of truth for all simulation state. The client sends only normalized input intent (`move: {x, y}`, `fire: bool`) — never positions, health, or scores. The server validates and clamps all inputs before applying them.

**Consequences**:

- Cheating via client modification is prevented
- All players see a consistent world state
- Client rendering depends entirely on server snapshots
- Slight input latency is inherent (no client-side prediction currently)

---

## ADR-002: Fixed-Timestep Simulation (60 Hz Tick, 20 Hz Broadcast)

**Status**: Accepted

**Context**: Variable-timestep simulations produce non-deterministic results. A fixed timestep ensures consistent physics regardless of server load.

**Decision**: The simulation runs at a fixed 60 Hz tick rate using `asyncio.sleep` with drift compensation. Snapshot broadcasts run on a separate loop at 20 Hz.

**Consequences**:

- Physics are deterministic across runs with the same inputs
- ~3 simulation ticks occur between each broadcast
- Projectile spawn freeze window (`ceil(tick_hz / snapshot_hz)` = 3 ticks) ensures the first visible snapshot shows bullets at muzzle origin
- CPU cost is bounded and predictable

---

## ADR-003: Dual JWT Tokens (Access + Game Token)

**Status**: Accepted

**Context**: The REST API and WebSocket server have different security requirements. Long-lived tokens for API access are inappropriate for ephemeral game connections.

**Decision**: Two token types:

1. **Access token** (~60 min): Used for REST API authentication
2. **Game token** (~60 sec): Used for a single WebSocket handshake, scoped to a specific lobby

**Consequences**:

- A stolen game token has a very short exploitation window
- Game tokens include `run_id` in the payload, preventing lobby spoofing
- Both services share `JWT_SECRET` for local validation (no token introspection needed)

---

## ADR-004: Service-to-Service Auth via X-SERVICE-SECRET Header

**Status**: Accepted

**Context**: The game server needs to post round scores to the backend. This is an internal service call that should not be accessible to external clients.

**Decision**: Use a shared secret (`SERVICE_SECRET`) sent in the `X-SERVICE-SECRET` HTTP header. The backend validates this header on protected endpoints.

**Consequences**:

- Simple to implement and reason about
- No need for OAuth or service mesh for internal calls
- The secret must be kept synchronized between services via environment variables
- Sufficient for the current single-host Docker Compose deployment

---

## ADR-005: Strategy Pattern for Bot AI (BotControlStrategy Protocol)

**Status**: Accepted

**Context**: Bots need different difficulty levels with distinct behaviors. Hard-coding behavior per difficulty would create a monolithic system.

**Decision**: Bot behavior is defined by the `BotControlStrategy` protocol. Each difficulty level provides a concrete strategy implementation. The `BotSystem` delegates all decision-making to the bot's assigned strategy.

```
BotControlStrategy (Protocol)
├── decide(view: BotWorldView) -> BotControlOutput
│
├── EasyBotStrategy
├── MediumBotStrategy
└── HardBotStrategy
```

**Consequences**:

- New bot behaviors can be added without modifying the `BotSystem`
- Each bot carries its own strategy instance, enabling per-bot customization
- Strategies receive a read-only `BotWorldView` — they cannot directly mutate game state
- The caller (ticker) is responsible for applying the returned `BotControlOutput`

---

## ADR-006: No Client Build Step (Vanilla JS ES Modules)

**Status**: Superseded by ADR-008

**Context**: A build step (Vite, Webpack) adds complexity for a project in early development. The client is intentionally simple.

**Decision**: The client uses plain JavaScript ES modules served directly by nginx. No transpilation, bundling, or build step is required.

**Consequences**:

- Zero setup: open browser, start playing
- Hot reload via nginx file serving (no dev server needed)
- No TypeScript type checking (JSDoc annotations used instead)
- Module imports must use explicit `.js` extensions
- Testing uses Vitest (for unit tests) and Playwright (for E2E tests)

---

## ADR-008: React UI with an External Canvas Game Store

**Status**: Accepted

**Context**: The static proof-of-concept validated the full auth-to-game path, but
the growing lobby, recovery, score, and match interfaces needed typed composition
and consistent state ownership. High-frequency snapshots should still avoid a full
React render on every animation frame.

**Decision**: Use Vite, React, and strict TypeScript for the product UI. Validate
network payloads with Zod. Keep authoritative snapshots in an external `GameStore`:
React subscribes for HUD changes, while Canvas reads and interpolates snapshots in
its own `requestAnimationFrame` loop. Build the client in a multi-stage Nginx image.

**Consequences**:

- Compile-time and runtime contract checks at service boundaries
- Composable accessible screens and explicit loading/error/recovery states
- Smooth Canvas rendering remains decoupled from React reconciliation
- Production requires a build step but ships only versioned static assets
- Node and browser tool versions are pinned in client configuration

---

## ADR-007: Bot as Player Subclass with Per-Bot Strategy

**Status**: Accepted

**Context**: Bots need to participate in the simulation identically to human players — they have positions, velocities, scores, and fire projectiles.

**Decision**: The `Bot` class extends `Player` with `is_bot=True` and a `strategy: BotControlStrategy` field. Bots are stored in the same `players` dict as human players and processed by the same physics systems.

**Consequences**:

- No special-casing in physics, collision, or rendering systems
- Bots appear in snapshots alongside human players
- Bot scores are excluded from persistence (filtered by `is_bot` flag)
- Lobby capacity includes bots; bots are evicted to admit human players
- Per-lobby bot count and difficulty are configurable via environment variables
