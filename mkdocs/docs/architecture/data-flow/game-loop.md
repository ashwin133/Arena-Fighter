# Game Input Loop

The client sends INPUT messages at ~20 Hz. The game server processes them during its 60 Hz simulation tick.

## One simulation, two callers

```mermaid
flowchart TD
    Keyboard[WebSocket] -->|Latest accepted action| Ticker[RoomTicker]
    Ticker -->|60 ticks per second| Sim[GameSimulation.step]
    Gym[ArenaEnv] -->|Decoded learner action| Sim
    Sim --> Bots[Sync bots and collect decisions]
    Bots --> Apply[Player.apply_action]
    Apply --> Physics[Active round movement and projectiles]
    Physics --> Round[Round timers and standings]
    Round --> Result[StepResult]
    Result --> Live[RoomTicker reports human scores at round end]
    Result --> RL[ArenaEnv computes reward and observation]
```

The live room holds its session lock while stepping. A new packet replaces the
queued action for that fighter. Between packets the fighter continues with the
previous controls. Reconnecting clears queued inputs and resets controls.
Training advances the same simulation synchronously without sockets or locks.

To debug a shot, start in `app/room/simulation.py`. Inspect the actions, then
step through `PlayerSystem` and `ProjectileSystem`. Existing shots move and
resolve collisions before new shots spawn. Newly fired shots wait three ticks
before moving, independent of the snapshot rate. The default collision distance
is 50 units (30 for the fighter plus 20 for the projectile).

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
5. **Gun rotation**: Rotates continuously at `gun_rotation_speed_rad_per_sec`
