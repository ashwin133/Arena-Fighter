# Game Server Services

This page details the internal behavior of each simulation subsystem. For how these systems compose and execute together, see the [Architecture](architecture.md) page — especially the [class diagram](architecture.md#class-diagram), [end-to-end lifecycle](architecture.md#end-to-end-player-lifecycle), and [tick execution order](architecture.md#tick-loop-execution-order).

---

## PlayerSystem

**Called by**: `RoomTicker._tick()` → Phase 3 (Simulation), only during `ACTIVE` phase.
**Depends on**: `Arena`, `MovementConfig`, `CombatConfig`.
**Mutates**: `Player.vel_x`, `vel_y`, `x`, `y`, `gun_angle`.

Handles per-tick player physics: velocity integration, drag, arena clamping, and gun rotation.

```mermaid
classDiagram
    class PlayerSystem {
        -_arena: Arena
        -_movement: MovementConfig
        -_combat: CombatConfig
        +step_players(players, dt)
        -_step_player(player, dt)
        -_rotate_gun(player, dt)
    }
    class Player {
        +vel_x, vel_y: float
        +accel_x, accel_y: float
        +x, y: float
        +gun_angle: float
        +step(dt, speed, arena, resistance)
    }
    class Arena {
        +clamp_position(x, y) tuple
    }
    PlayerSystem --> Player : iterates
    PlayerSystem --> Arena : clamps position
```

```mermaid
sequenceDiagram
    participant PS as PlayerSystem
    participant P as Player
    participant A as Arena

    loop For each player in state.players
        PS->>P: step(dt, player_speed, arena, air_resistance)
        Note over P: 1. vel += accel * speed * dt<br/>2. vel *= (1 - resistance * dt)<br/>3. next_pos = pos + vel * dt
        P->>A: clamp_position(next_x, next_y)
        A-->>P: (clamped_x, clamped_y)
        Note over P: Zero velocity component<br/>if wall was hit
        P->>P: Update x, y

        PS->>P: Rotate gun_angle<br/>+= rotation_speed * dt (mod 2π)
    end
```

---

## ProjectileSystem

**Called by**: `RoomTicker._tick()` → Phase 3 (Simulation), only during `ACTIVE` phase.
**Depends on**: `Arena`, `CombatConfig`, `RoomClock`, `ProjectileIdGenerator`, `ScoreSystem`.
**Mutates**: `RoomState.projectiles` (add/remove), `Player.score` (via ScoreSystem), `Player.last_fire_time`.

Advances projectile positions, handles wall bouncing, player-projectile collisions, and lifetime expiry. Also spawns new projectiles when players fire.

```mermaid
classDiagram
    class ProjectileSystem {
        -_arena: Arena
        -_combat: CombatConfig
        -_clock: RoomClock
        -_projectile_ids: ProjectileIdGenerator
        -_score_system: ScoreSystem
        -_spawn_freeze_ticks: int
        +update(state, dt)
        -_step_projectiles(state, dt) list
        -_spawn_projectiles(state)
        -_advance_projectile(state, proj, dt) bool
        -_find_hit_player(state, proj) Player?
        -_create_projectile(player) Projectile
    }
    class Projectile {
        +x, y: float
        +vx, vy: float
        +remaining_lifetime_seconds: float
        +spawn_freeze_ticks: int
        +step(dt)
        +is_expired() bool
        +bounce_within_bounds(w, h, r)
    }
    class ScoreSystem {
        +apply_hit(target, shooter)
    }
    ProjectileSystem --> Projectile : manages
    ProjectileSystem --> ScoreSystem : scoring on hit
    ProjectileSystem --> Arena : wall bounce
```

```mermaid
sequenceDiagram
    participant PrS as ProjectileSystem.update()
    participant Proj as Projectile
    participant A as Arena
    participant SS as ScoreSystem
    participant P as Player

    Note over PrS: Step 1: Move existing projectiles
    loop For each projectile
        alt spawn_freeze_ticks > 0
            PrS->>Proj: Decrement freeze counter (skip movement)
        else Normal movement
            PrS->>Proj: step(dt) → pos += vel * dt
            PrS->>Proj: bounce_within_bounds(arena_w, arena_h, radius)
            Note over Proj: Reflect velocity on wall contact
        end

        PrS->>Proj: is_expired()?
        alt Lifetime <= 0
            PrS->>PrS: Remove from list
        end

        loop For each player
            PrS->>PrS: Circle-circle collision?<br/>dist² <= (player_r + proj_r)²
            alt Collision detected
                PrS->>SS: apply_hit(target=player, shooter=owner)
                Note over SS: shooter.score += 1<br/>(unless self-hit)<br/>target.score -= 1
                PrS->>PrS: Remove projectile
            end
        end
    end

    Note over PrS: Step 2: Spawn new projectiles
    loop For each player where fire_pressed
        PrS->>PrS: Check cooldown elapsed since last_fire_time
        alt Cooldown satisfied
            PrS->>PrS: Calculate gun tip position<br/>(player_radius + gun_barrel_length along gun_angle)
            PrS->>PrS: Create Projectile at gun tip<br/>with velocity along gun_angle
            PrS->>P: Update last_fire_time
            Note over PrS: New projectile has<br/>spawn_freeze_ticks = 3<br/>(stays at muzzle for ~3 ticks)
        end
    end
```

**Key behaviors**:

- Projectiles **bounce** off arena walls (they don't despawn at boundaries)
- Lifetime: `projectile_lifetime_seconds` (default 5.0s)
- Self-hit: only the -1 penalty applies (no +1 for shooter)
- Spawn freeze: `ceil(tick_hz / snapshot_hz)` ticks ≈ 3 ticks at 60/20 Hz — ensures the first snapshot clients see shows the bullet at the muzzle

---

## BotSystem

**Called by**: `RoomTicker._tick()` → Phase 1 (`sync_bots`) and Phase 2 (`compute_bot_controls`).
**Depends on**: `SpawnStrategy`, list of `BotControlStrategy`.
**Mutates**: `RoomState.players` (add/remove bots). Does **not** directly mutate bot player state — returns control outputs for the ticker to apply.

```mermaid
classDiagram
    class BotSystem {
        -_spawn_strategy: SpawnStrategy
        -_strategies: list~BotControlStrategy~
        +sync_bots(state)
        +compute_bot_controls(state) dict
        -_desired_bot_count(state) int
    }

    class BotControlStrategy {
        <<protocol>>
        +decide(view: BotWorldView) BotControlOutput
    }

    class HeuristicBotStrategy {
        -_profile: BotProfile
        +decide(view) BotControlOutput
        -_nearest_target(me, others) BotPlayerView?
        -_compute_controls_for(me, target, tick) BotControlOutput
    }

    class BotProfile {
        +movement_scale: float
        +preferred_distance: float
        +distance_band: float
        +strafe_scale: float
        +max_fire_distance: float
    }

    class BotWorldView {
        +me: BotPlayerView
        +others: list~BotPlayerView~
        +tick: int
        +phase: RoundPhase
    }

    class BotControlOutput {
        +move_x: float
        +move_y: float
        +fire: bool
    }

    class Bot {
        +strategy: BotControlStrategy
    }

    HeuristicBotStrategy ..|> BotControlStrategy
    HeuristicBotStrategy --> BotProfile : tuned by
    BotSystem --> BotControlStrategy : delegates to
    Bot --> BotControlStrategy : carries
    BotSystem ..> BotWorldView : builds
    BotControlStrategy ..> BotControlOutput : returns
```

### Bot Lifecycle (sync_bots)

```mermaid
sequenceDiagram
    participant BS as BotSystem
    participant State as RoomState
    participant Spawn as SpawnStrategy

    BS->>BS: Count human players
    BS->>BS: desired = min(configured_bots,<br/>max_players - human_count)
    BS->>BS: Count current bots

    alt current_bots > desired
        loop Remove excess
            BS->>State: Remove last bot from players dict
        end
    else current_bots < desired
        loop Add missing
            BS->>BS: Pick next strategy from config
            BS->>BS: Generate bot ID ("bot-1", "bot-2", ...)
            BS->>Spawn: spawn(len(players))
            Spawn-->>BS: (x, y)
            BS->>State: players[bot_id] = Bot(id, x, y, strategy)
        end
    end
```

### Bot AI Decision (compute_bot_controls)

```mermaid
sequenceDiagram
    participant BS as BotSystem
    participant Bot as Bot Player
    participant Strat as HeuristicBotStrategy
    participant Profile as BotProfile

    BS->>BS: Build BotPlayerView for ALL players<br/>(id, x, y, gun_angle)

    loop For each Bot in state.players
        BS->>BS: Create BotPlayerView(me) for this bot
        BS->>BS: Create others list (all views except self)
        BS->>BS: Build BotWorldView(me, others, tick, phase)

        BS->>Strat: strategy.decide(world_view)

        alt phase != ACTIVE
            Strat-->>BS: IDLE (move=0, fire=false)
        else
            Strat->>Strat: Find nearest target
            Note over Strat: Euclidean distance to all others
            Strat->>Profile: Read preferred_distance, strafe_scale, etc.
            Strat->>Strat: Compute movement vector<br/>(approach/retreat + strafe)
            Strat->>Strat: Check gun alignment < 10°<br/>AND distance < max_fire_distance
            Strat-->>BS: BotControlOutput(move_x, move_y, fire)
        end
    end

    BS-->>BS: Return {bot_id: BotControlOutput}

    Note over BS: Ticker then applies these outputs:<br/>bot.accel_x = output.move_x<br/>bot.accel_y = output.move_y<br/>bot.fire_pressed = output.fire
```

### Bot Difficulty Profiles

| Profile | `movement_scale` | `preferred_distance` | `strafe_scale` | `max_fire_distance` |
|---------|-----------------|---------------------|----------------|---------------------|
| Easy | Low | Far | Weak | Short |
| Medium | Moderate | Medium | Moderate | Medium |
| Hard | High | Close | Strong | Long |

---

## RoundSystem

**Called by**: `RoomTicker._tick()` → Phase 1 (`maybe_start_round`) and Phase 4 (`step`).
**Depends on**: `RoundConfig`, `RoomClock`, `SpawnStrategy`, `ProjectileIdGenerator`.
**Mutates**: `RoomState.phase`, `phase_remaining_seconds`, `round`, `last_completed_round`, `last_round_top_players`, player positions/scores (on reset).
**Returns**: `RoundScoreBatch` when an active round completes (or `None`).

```mermaid
classDiagram
    class RoundSystem {
        -_config: RoundConfig
        -_clock: RoomClock
        -_spawn_strategy: SpawnStrategy
        -_projectile_ids: ProjectileIdGenerator
        +maybe_start_round(state)
        +step(state, dt) RoundScoreBatch?
        -_maybe_complete_active_round(state) RoundScoreBatch?
        -_advance_countdown(state, dt)
        -_build_score_batch(state) RoundScoreBatch?
        -_build_top_players(state) list
    }

    class RoundConfig {
        +round_length_seconds: float
        +round_end_ack_seconds: float
        +countdown_seconds: float
    }

    class RoundPhase {
        <<enum>>
        WAITING
        ACTIVE
        ROUND_END
        COUNTDOWN
    }

    RoundSystem --> RoundConfig
    RoundSystem --> RoomClock
    RoundSystem --> SpawnStrategy
```

### Phase State Machine

```mermaid
statediagram-v2
    [*] --> WAITING: Room created
    WAITING --> ACTIVE: Human connects<br/>(maybe_start_round)
    ACTIVE --> ROUND_END: 60s timer expires<br/>(score batch emitted)
    ROUND_END --> COUNTDOWN: 3s ack expires
    COUNTDOWN --> ACTIVE: 10s countdown expires<br/>AND humans present<br/>(players respawn, scores reset)
    COUNTDOWN --> WAITING: 10s countdown expires<br/>AND no humans
    ACTIVE --> WAITING: All players leave<br/>(reset_if_empty)
```

### Round Transition Sequence

```mermaid
sequenceDiagram
    participant RS as RoundSystem
    participant State as RoomState
    participant Clk as RoomClock
    participant Spawn as SpawnStrategy

    Note over RS: maybe_start_round() — called every tick
    alt phase == WAITING && humans present
        RS->>State: phase = ACTIVE
        RS->>Clk: reset_round()
        Note over Clk: round_elapsed_seconds = 0
    end

    Note over RS: step() — called every tick
    alt phase == ACTIVE
        RS->>Clk: Check round_elapsed >= 60s
        alt Round complete
            RS->>State: phase = ROUND_END
            RS->>State: phase_remaining = 3.0s
            RS->>State: last_completed_round = round
            RS->>State: Capture top 5 standings
            RS->>RS: Build RoundScoreBatch<br/>(human players only)
            RS-->>RS: Return batch to ticker
        end
    else phase == ROUND_END
        RS->>State: phase_remaining -= dt
        alt Timer expired
            RS->>State: phase = COUNTDOWN
            RS->>State: phase_remaining = 10.0s
        end
    else phase == COUNTDOWN
        RS->>State: phase_remaining -= dt
        alt Timer expired
            RS->>State: round += 1
            loop For each player
                RS->>Spawn: spawn(index)
                RS->>State: Reset player position, score = 0
            end
            RS->>State: Clear all projectiles
            RS->>Clk: reset_round()
            alt Humans still connected
                RS->>State: phase = ACTIVE
            else No humans
                RS->>State: phase = WAITING
            end
        end
    end
```

---

## ScoreSystem

**Called by**: `ProjectileSystem._advance_projectile()` on collision detection.
**Mutates**: `Player.score`.

The simplest subsystem — just applies scoring rules on hit.

```mermaid
classDiagram
    class ScoreSystem {
        +apply_hit(target: Player, shooter: Player?)
    }

    class Player {
        +score: int
    }

    ScoreSystem --> Player : modifies score
```

| Scenario | Shooter Score | Target Score |
|----------|-------------|-------------|
| Hit by another player | +1 | -1 |
| Self-hit | (no change) | -1 |
| Target is None | (no-op) | (no-op) |

---

## RoomSnapshotBroadcaster

**Runs as**: Independent async task at 20 Hz (parallel to tick loop).
**Depends on**: `RoomState`, `CombatConfig`.
**Reads**: All state (under lock). **Writes**: Nothing — purely read-only + network send.

See [Snapshot Broadcast](../../architecture/data-flow/snapshot-broadcast.md) for the full sequence diagram.

The broadcaster:

1. **Acquires** the state lock
2. **Copies** all players, projectiles, connections, metadata into local variables
3. **Releases** the lock (minimizing lock hold time)
4. **Builds** personalized `SnapshotMessage` per connected client (`is_you=true` for their player)
5. **Sends** all payloads in parallel (tolerates individual send failures)

---

## RoomClock

**Used by**: `RoomTicker` (advance), `RoundSystem` (check + reset), `ProjectileSystem` (fire cooldown).

Tracks two independent timers:

| Timer | Advances When | Resets When |
|-------|--------------|-------------|
| `elapsed_seconds` | Every tick (always) | Room empties (`reset_if_empty`) |
| `round_elapsed_seconds` | Every tick during `ACTIVE` phase | Round starts or countdown completes |

---

## PlayerEventReceiver

**Created by**: `GameRoom.register()` for each connected player.
**Runs**: In the WebSocket handler coroutine (`receiver.run()`).

Sits in a loop reading JSON from the WebSocket, validating it as an `InputMessage`, and calling the bound handler (which acquires the state lock and calls `player.apply_input()`).

```mermaid
sequenceDiagram
    participant WS as WebSocket
    participant Recv as PlayerEventReceiver
    participant Room as GameRoom
    participant State as RoomState
    participant P as Player

    loop Until disconnect
        WS-->>Recv: receive_json()
        Recv->>Recv: Validate type == "input"
        Recv->>Recv: Parse InputMessage
        Recv->>Room: handle_input(message)
        Room->>State: Acquire lock
        Room->>P: player.apply_input(message)
        Note over P: Check seq > last_seq<br/>Normalize move vector<br/>Update accel, fire_pressed
        Room->>State: Release lock
    end
```
