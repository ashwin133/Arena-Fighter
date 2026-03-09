# Game Input Loop

The client sends INPUT messages at ~20 Hz. The game server processes them during its 60 Hz simulation tick.

## Client to Server Input Flow

```mermaid
sequenceDiagram
    participant KB as Keyboard
    participant C as Client
    participant G as Game Server
    participant PS as PlayerSystem

    loop Every ~50ms (20 Hz)
        KB->>C: keydown / keyup events
        C->>C: computeMoveVector(pressedKeys)
        C->>C: computeFirePressed(pressedKeys)
        C->>C: Increment inputSeq
        C->>G: INPUT {type:"input", seq, move:{x,y}, fire}
    end

    G->>G: Validate & clamp move.x, move.y to [-1, 1]
    G->>G: Check seq > last_seq (drop stale)
    G->>G: Rate-limit check (>120/sec = drop)
    G->>PS: player.apply_input(message)
    PS->>PS: Normalize move vector (clamp to unit circle)
    PS->>PS: Update accel_x, accel_y, fire_pressed
```

## Server Tick Processing

```mermaid
sequenceDiagram
    participant T as RoomTicker (60 Hz)
    participant BS as BotSystem
    participant PS as PlayerSystem
    participant PrS as ProjectileSystem
    participant SS as ScoreSystem
    participant RS as RoundSystem

    loop Every ~16.67ms (60 Hz)
        T->>T: Advance elapsed clock
        T->>BS: sync_bots(state)<br/>Add/remove bots to match config
        T->>T: reset_if_empty()<br/>Reset room if no players
        T->>RS: maybe_start_round(state)<br/>Transition waiting → active

        T->>BS: compute_bot_controls(state)
        BS-->>T: {bot_id: {move_x, move_y, fire}}
        T->>T: Apply bot controls to bot players

        alt Phase == ACTIVE
            T->>T: Advance round clock
            T->>PS: step_players(players, dt)
            Note over PS: Apply velocity, drag, arena clamping,<br/>gun rotation, projectile spawning
            T->>PrS: update(state, dt)
            Note over PrS: Move projectiles, bounce off walls,<br/>check collisions, despawn expired
            T->>T: Increment tick counter
        end

        T->>RS: step(state, dt)
        Note over RS: Check round timer,<br/>transition phases,<br/>emit score batch on round end
    end
```

## INPUT Message Schema

```json
{
  "type": "input",
  "seq": 42,
  "move": { "x": -0.707, "y": 0.707 },
  "fire": true
}
```

| Field | Type | Description |
|-------|------|-------------|
| `seq` | int | Monotonically increasing sequence number |
| `move.x` | float | Horizontal intent, clamped to `[-1, 1]` |
| `move.y` | float | Vertical intent, clamped to `[-1, 1]` |
| `fire` | bool | Whether fire button is pressed |

The move vector is normalized to the unit circle if its magnitude exceeds 1.0.

## Player Physics

Each tick, the player's state is updated:

1. **Acceleration**: `vel += accel * player_speed * dt`
2. **Drag**: `vel *= max(0, 1 - air_resistance * dt)`
3. **Position**: `pos += vel * dt`
4. **Arena clamping**: Position clamped to arena bounds; velocity zeroed on wall contact
5. **Gun rotation**: Rotates toward target angle at `gun_rotation_speed_rad_per_sec`
