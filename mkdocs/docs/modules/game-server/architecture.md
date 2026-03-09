# Game Server Architecture

## How to Read This Section

The game server has several interacting subsystems. This page provides the **big picture** — how classes relate to each other and how the major sequences connect. The [Services](services.md) page then dives into each subsystem's internal behavior.

**Reading order:**

1. **Class diagram** (below) — understand what objects exist and how they compose
2. **End-to-end lifecycle** — see the full player journey from connect to disconnect
3. **Tick loop** — the core simulation heartbeat that drives everything
4. **Room lifecycle** — how rooms start, run, and shut down
5. **Player registration** — what happens when a WebSocket connects
6. **State locking** — how concurrent access is coordinated

Then read [Services](services.md) for the detailed sequence diagrams of each subsystem (PlayerSystem, ProjectileSystem, BotSystem, RoundSystem, ScoreSystem).

---

## Class Diagram

This is the complete class structure of the game server. `GameRoom` is the top-level facade; everything else composes beneath it.

```mermaid
classDiagram
    direction TB

    class GameRoom {
        -_state: RoomState
        -_ticker: RoomTicker
        -_snapshots: RoomSnapshotBroadcaster
        -_combat_config: CombatConfig
        -_spawn_strategy: SpawnStrategy
        +start()
        +stop()
        +register(run_id, player_id, ws) PlayerEventReceiver
        +unregister(player_id, ws)
        +update_input(player_id, msg)
        +build_snapshot_for(player_id) dict
    }

    class RoomState {
        +run_id: str
        +max_players: int
        +tick: int
        +round: int
        +phase: RoundPhase
        +phase_remaining_seconds: float
        +last_completed_round: int
        +last_round_top_players: list
        +clock: RoomClock
        +players: dict~str, Player~
        +projectiles: list~Projectile~
        +projectile_ids: ProjectileIdGenerator
        +connections: dict~str, WebSocket~
        +lock: asyncio.Lock
        +reset_if_empty() bool
    }

    class RoomTicker {
        -_state: RoomState
        -_tick_hz: int
        -_clock: RoomClock
        -_player_system: PlayerSystem
        -_projectile_system: ProjectileSystem
        -_bot_system: BotSystem
        -_score_system: ScoreSystem
        -_round_system: RoundSystem
        -_round_score_reporter: RoundScoreReporter
        -_task: asyncio.Task
        +start()
        +stop()
        -_run()
        -_tick(dt)
    }

    class RoomSnapshotBroadcaster {
        -_state: RoomState
        -_snapshot_hz: int
        -_combat_payload: dict
        -_task: asyncio.Task
        +start()
        +stop()
        -_run()
        -_build_snapshots() list
        -_broadcast(payloads)
    }

    class Player {
        +player_id: str
        +is_bot: bool
        +x: float
        +y: float
        +gun_angle: float
        +score: int
        +vel_x: float
        +vel_y: float
        +accel_x: float
        +accel_y: float
        +fire_pressed: bool
        +last_fire_time: float
        +last_seq: int
        +apply_input(msg)
        +step(dt, accel_scale, arena, resistance)
        +snapshot(is_you) PlayerSnapshot
    }

    class Bot {
        +strategy: BotControlStrategy
    }

    class Projectile {
        +projectile_id: str
        +owner_id: str
        +x: float
        +y: float
        +vx: float
        +vy: float
        +remaining_lifetime_seconds: float
        +spawn_freeze_ticks: int
        +step(dt)
        +is_expired() bool
        +bounce_within_bounds(w, h, r)
        +snapshot() ProjectileSnapshot
    }

    class PlayerSystem {
        -_arena: Arena
        -_movement: MovementConfig
        -_combat: CombatConfig
        +step_players(players, dt)
    }

    class ProjectileSystem {
        -_arena: Arena
        -_combat: CombatConfig
        -_clock: RoomClock
        -_projectile_ids: ProjectileIdGenerator
        -_score_system: ScoreSystem
        -_spawn_freeze_ticks: int
        +update(state, dt)
    }

    class BotSystem {
        -_spawn_strategy: SpawnStrategy
        -_strategies: list~BotControlStrategy~
        +sync_bots(state)
        +compute_bot_controls(state) dict
    }

    class RoundSystem {
        -_config: RoundConfig
        -_clock: RoomClock
        -_spawn_strategy: SpawnStrategy
        -_projectile_ids: ProjectileIdGenerator
        +maybe_start_round(state)
        +step(state, dt) RoundScoreBatch?
    }

    class ScoreSystem {
        +apply_hit(target, shooter)
    }

    class RoomClock {
        +elapsed_seconds: float
        +round_elapsed_seconds: float
        +advance_elapsed(dt)
        +advance_round(dt)
        +reset_round()
        +reset_all()
    }

    class Arena {
        +width: float
        +height: float
        +clamp_position(x, y) tuple
        +contains(x, y) bool
    }

    class SpawnStrategy {
        -_arena: Arena
        -_spacing: float
        +spawn(player_count) tuple
    }

    class PlayerEventReceiver {
        -_websocket: WebSocket
        -_handler: Callable
        +run()
        +read_input() InputMessage
    }

    class BotControlStrategy {
        <<protocol>>
        +decide(view: BotWorldView) BotControlOutput
    }

    class HeuristicBotStrategy {
        -_profile: BotProfile
        +decide(view) BotControlOutput
    }

    class RoundScoreReporter {
        <<abstract>>
        +submit(batch)
        +close()
    }

    class BackendRoundScoreReporter {
        -_backend_base_url: str
        -_service_secret: str
        +submit(batch)
        +close()
    }

    class NoOpRoundScoreReporter {
        +submit(batch)
        +close()
    }

    %% Composition relationships
    GameRoom *-- RoomState
    GameRoom *-- RoomTicker
    GameRoom *-- RoomSnapshotBroadcaster
    GameRoom *-- SpawnStrategy

    RoomState *-- RoomClock
    RoomState o-- Player : players dict
    RoomState o-- Projectile : projectiles list

    RoomTicker *-- PlayerSystem
    RoomTicker *-- ProjectileSystem
    RoomTicker *-- BotSystem
    RoomTicker *-- ScoreSystem
    RoomTicker *-- RoundSystem
    RoomTicker --> RoundScoreReporter

    PlayerSystem --> Arena
    ProjectileSystem --> Arena
    ProjectileSystem --> ScoreSystem
    ProjectileSystem --> RoomClock
    BotSystem --> SpawnStrategy
    RoundSystem --> RoomClock
    RoundSystem --> SpawnStrategy
    SpawnStrategy --> Arena

    %% Inheritance
    Bot --|> Player
    HeuristicBotStrategy ..|> BotControlStrategy
    BackendRoundScoreReporter --|> RoundScoreReporter
    NoOpRoundScoreReporter --|> RoundScoreReporter
    Bot --> BotControlStrategy

    %% GameRoom creates PlayerEventReceiver
    GameRoom ..> PlayerEventReceiver : creates on register
```

### Key Relationships

| Relationship | Description |
|-------------|-------------|
| `GameRoom` **owns** `RoomState`, `RoomTicker`, `RoomSnapshotBroadcaster` | Facade pattern — `GameRoom` composes and coordinates everything |
| `RoomTicker` **owns** all simulation systems | The ticker orchestrates the per-tick execution order |
| `RoomState` **contains** `Player` dict, `Projectile` list, `RoomClock` | Central mutable state, protected by `asyncio.Lock` |
| `Bot` **extends** `Player` | Bots participate in physics identically to humans |
| `Bot` **has a** `BotControlStrategy` | Strategy pattern — each bot carries its own decision-making |
| `ProjectileSystem` **uses** `ScoreSystem` | Collision detection triggers scoring |
| `RoundSystem` **uses** `SpawnStrategy` | Round reset respawns all players |
| `RoomTicker` **uses** `RoundScoreReporter` | Fire-and-forget score POST at round end |

---

## End-to-End Player Lifecycle

This diagram shows how a single player's journey connects all the major subsystems. Each numbered step is detailed in its own sequence diagram elsewhere in the docs.

```mermaid
sequenceDiagram
    participant C as Client
    participant WS as WebSocket Handler<br/>(main.py)
    participant Room as GameRoom
    participant Recv as PlayerEventReceiver
    participant State as RoomState
    participant Ticker as RoomTicker
    participant Snap as SnapshotBroadcaster
    participant Reporter as ScoreReporter

    Note over C,Reporter: ① WebSocket Handshake (see data-flow/ws-handshake)
    C->>WS: WS Connect + HELLO
    WS->>WS: Validate game_token JWT
    WS->>Room: register(run_id, player_id, ws)

    Note over Room,State: ② Player Registration (see below)
    Room->>State: Lock → spawn player → unlock
    Room-->>WS: PlayerEventReceiver

    WS-->>C: WELCOME + initial SNAPSHOT

    Note over C,Reporter: ③ Game Session (two concurrent loops)

    par Input Loop (client-driven)
        loop Every ~50ms
            C->>Recv: INPUT {seq, move, fire}
            Recv->>State: player.apply_input(msg)
        end
    and Tick Loop (server-driven, 60 Hz)
        loop Every ~16.67ms
            Ticker->>State: Lock
            Ticker->>Ticker: BotSystem → PlayerSystem → ProjectileSystem → RoundSystem
            Note over Ticker: Score batch emitted at round end
            Ticker->>State: Unlock
        end
    and Snapshot Broadcast (server-driven, 20 Hz)
        loop Every ~50ms
            Snap->>State: Lock → copy state → unlock
            Snap-->>C: SNAPSHOT
        end
    end

    Note over C,Reporter: ④ Round End → Score Persistence
    Ticker->>Reporter: submit(score_batch)
    Reporter->>Reporter: asyncio.create_task(POST /api/scores/round)

    Note over C,Reporter: ⑤ Disconnect
    C->>WS: Close
    WS->>Room: unregister(player_id, ws)
    Room->>State: Lock → remove player + connection → unlock
```

### How the Sequences Connect

The numbered steps above map to detailed diagrams:

| Step | What Happens | Detailed Diagram |
|------|-------------|------------------|
| ① Handshake | JWT validation, room lookup, WELCOME reply | [WebSocket Handshake](../../architecture/data-flow/ws-handshake.md) |
| ② Registration | Player spawn, bot eviction, reconnect handling | [Player Registration](#player-registration-flow) (below) |
| ③a Input Loop | Client sends INPUT, receiver validates & applies | [Game Loop](../../architecture/data-flow/game-loop.md) |
| ③b Tick Loop | 60 Hz subsystem execution chain | [Tick Loop Execution Order](#tick-loop-execution-order) (below) |
| ③c Snapshot | 20 Hz state copy → per-client personalization → broadcast | [Snapshot Broadcast](../../architecture/data-flow/snapshot-broadcast.md) |
| ④ Scoring | Round end triggers async HTTP POST | [Score Persistence](../../architecture/data-flow/score-persistence.md) |
| ⑤ Disconnect | Player removed, room may reset if empty | [Player Registration](#player-registration-flow) (below) |

The three concurrent loops (③a, ③b, ③c) are the heart of the game server. They all access `RoomState` through its `asyncio.Lock`:

```mermaid
graph TB
    subgraph "Concurrent Async Loops"
        InputLoop["Input Receive Loop<br/>(per player, client-driven)"]
        TickLoop["Tick Loop<br/>(60 Hz, single task)"]
        SnapLoop["Snapshot Loop<br/>(20 Hz, single task)"]
    end

    State["RoomState<br/>(shared mutable state)"]
    Lock["asyncio.Lock"]

    InputLoop -->|"acquire lock → apply_input → release"| Lock
    TickLoop -->|"acquire lock → full tick → release"| Lock
    SnapLoop -->|"acquire lock → copy state → release"| Lock
    Lock -->|"protects"| State
```

---

## Subsystem Composition

```mermaid
graph TB
    subgraph "GameRoom (Facade)"
        State["RoomState<br/>(shared mutable state)"]
    end

    subgraph "Async Loops"
        Ticker["RoomTicker<br/>(60 Hz sim loop)"]
        Broadcaster["RoomSnapshotBroadcaster<br/>(20 Hz broadcast)"]
    end

    subgraph "Simulation Systems (called by Ticker)"
        PS["PlayerSystem<br/>movement, gun rotation"]
        PrS["ProjectileSystem<br/>movement, collision, spawning"]
        BS["BotSystem<br/>spawn/prune, AI decisions"]
        SS["ScoreSystem<br/>hit scoring"]
        RS["RoundSystem<br/>phase transitions, reset"]
    end

    subgraph "Infrastructure"
        Reporter["RoundScoreReporter<br/>async HTTP POST"]
        Arena["Arena<br/>bounds, clamping"]
        Spawn["SpawnStrategy<br/>deterministic positions"]
        Clock["RoomClock<br/>elapsed + round timers"]
    end

    Ticker --> State
    Broadcaster --> State
    Ticker --> PS
    Ticker --> PrS
    Ticker --> BS
    Ticker --> RS
    Ticker --> Reporter
    PS --> Arena
    PrS --> Arena
    PrS --> SS
    RS --> Spawn
    RS --> Clock
    BS --> Spawn
    Ticker --> Clock
```

---

## Tick Loop Execution Order

Each simulation tick executes subsystems in a **strict order** within a single state lock acquisition. The order matters — bots must be synced before their controls are computed, and player physics must run before projectile collision detection.

```mermaid
sequenceDiagram
    participant T as RoomTicker._tick()
    participant Clk as RoomClock
    participant BS as BotSystem
    participant RS as RoundSystem
    participant PS as PlayerSystem
    participant PrS as ProjectileSystem
    participant Rep as ScoreReporter

    T->>T: Acquire state lock

    rect rgb(40, 40, 60)
        Note over T,PrS: Phase 1: Pre-simulation setup
        T->>Clk: advance_elapsed(dt)
        T->>BS: sync_bots(state)
        Note over BS: Add/remove bots to match<br/>config vs. human count
        T->>T: state.reset_if_empty()
        Note over T: Reset room if 0 players
        T->>RS: maybe_start_round(state)
        Note over RS: WAITING → ACTIVE<br/>if human present
    end

    rect rgb(40, 60, 40)
        Note over T,PrS: Phase 2: Bot AI
        T->>BS: compute_bot_controls(state)
        Note over BS: For each Bot:<br/>1. Build BotWorldView<br/>2. Call strategy.decide()<br/>3. Return BotControlOutput
        T->>T: Apply bot controls<br/>(set accel_x, accel_y, fire on each bot)
    end

    rect rgb(60, 40, 40)
        Note over T,PrS: Phase 3: Simulation (only during ACTIVE phase)
        alt Phase == ACTIVE
            T->>Clk: advance_round(dt)
            T->>PS: step_players(players, dt)
            Note over PS: For each player:<br/>• velocity += accel * speed * dt<br/>• velocity *= drag<br/>• position += velocity * dt<br/>• clamp to arena<br/>• rotate gun
            T->>PrS: update(state, dt)
            Note over PrS: • Move existing projectiles<br/>• Bounce off walls<br/>• Check collisions → score<br/>• Despawn expired<br/>• Spawn new (fire_pressed)
            T->>T: state.tick += 1
        end
    end

    rect rgb(40, 40, 80)
        Note over T,Rep: Phase 4: Round lifecycle
        T->>RS: step(state, dt)
        Note over RS: Check phase timers:<br/>ACTIVE → ROUND_END (if timer expired)<br/>ROUND_END → COUNTDOWN<br/>COUNTDOWN → ACTIVE/WAITING
        RS-->>T: RoundScoreBatch (or None)
    end

    T->>T: Release state lock

    opt Score batch returned
        T->>Rep: submit(score_batch)
        Note over Rep: asyncio.create_task(_send)<br/>Fire-and-forget HTTP POST
    end
```

### Why This Order?

| Phase | Why it runs here |
|-------|-----------------|
| **1. Setup** | Bots must exist before we compute their AI. The round must be started before simulation runs. |
| **2. Bot AI** | Bot decisions are computed from the *current* state, before physics changes it. |
| **3. Simulation** | Player movement runs before projectile updates so projectiles collide with *new* positions. |
| **4. Round lifecycle** | Phase transitions happen after simulation so the round timer reflects the tick that just ran. Score batches are emitted *outside* the lock to avoid blocking. |

---

## Room Lifecycle

```mermaid
sequenceDiagram
    participant App as FastAPI Lifespan
    participant Room as GameRoom
    participant Ticker as RoomTicker
    participant Snap as SnapshotBroadcaster

    Note over App: Server startup
    loop For each lobby (lobby-1, lobby-2, lobby-3)
        App->>Room: Create GameRoom(lobby_id, max_players, ...)
        App->>Room: start()
        Room->>Ticker: start() → asyncio.create_task(_run)
        Room->>Snap: start() → asyncio.create_task(_run)
        Note over Ticker,Snap: Both loops now running<br/>but idle (WAITING phase,<br/>no players)
    end

    Note over App: Server running...
    Note over Ticker: Tick loop runs continuously.<br/>sync_bots() and reset_if_empty()<br/>handle the no-player case.

    Note over App: Server shutdown (SIGTERM)
    loop For each room
        App->>Room: stop()
        Room->>Ticker: stop() → cancel task
        Room->>Snap: stop() → cancel task
        Ticker->>Ticker: await ScoreReporter.close()
        Note over Ticker: Waits for any in-flight<br/>score POST to complete
    end
```

---

## Player Registration Flow

This happens inside `GameRoom.register()` when a validated WebSocket connects.

```mermaid
sequenceDiagram
    participant WS as WebSocket Handler
    participant Room as GameRoom
    participant State as RoomState
    participant Spawn as SpawnStrategy

    WS->>Room: register(run_id, player_id, websocket)
    Room->>State: Acquire lock

    Room->>Room: Validate run_id matches room

    alt run_id mismatch
        Room-->>WS: raise ValueError
    end

    alt Player already exists (reconnect)
        Room->>State: connections[player_id] = new websocket
        Room->>State: Reset accel, fire state
        Room->>Room: Close old websocket (if different)
        Note over Room: Position, score, velocity preserved
    else New player
        alt Room full AND has bots
            Room->>State: Remove one bot from players dict
            Note over Room: Human always takes priority<br/>over bots
        else Room full AND no bots
            Room-->>WS: raise RoomFullError
        end
        Room->>Spawn: spawn(len(players))
        Spawn-->>Room: (x, y)
        Room->>State: players[player_id] = Player(id, x, y)
        Room->>State: connections[player_id] = websocket
    end

    Room->>State: Release lock

    Room->>Room: Create PlayerEventReceiver<br/>(binds handle_input callback)
    Room-->>WS: Return PlayerEventReceiver
    Note over WS: Caller sends WELCOME,<br/>then calls receiver.run()<br/>to enter input loop
```

---

## State Locking

All access to `RoomState` is protected by an `asyncio.Lock`. Three concurrent async tasks contend for this lock:

```mermaid
sequenceDiagram
    participant IL as Input Loop<br/>(per player)
    participant TL as Tick Loop<br/>(60 Hz)
    participant SL as Snapshot Loop<br/>(20 Hz)
    participant Lock as asyncio.Lock
    participant State as RoomState

    Note over IL,State: These three loops run concurrently

    IL->>Lock: acquire()
    Lock-->>IL: granted
    IL->>State: player.apply_input(msg)
    IL->>Lock: release()

    TL->>Lock: acquire()
    Lock-->>TL: granted
    TL->>State: Full tick (bots, physics, projectiles, rounds)
    TL->>Lock: release()

    SL->>Lock: acquire()
    Lock-->>SL: granted
    SL->>State: Copy players, projectiles, connections, metadata
    SL->>Lock: release()
    SL->>SL: Build per-client payloads (no lock needed)
    SL->>SL: Send to all clients (no lock needed)
```

This ensures:

- **Atomicity**: Player registration/unregistration completes fully before any tick runs
- **Consistency**: Each tick sees all players and projectiles in a coherent state
- **Snapshot isolation**: Broadcasts capture a point-in-time view, not a partially-updated state
