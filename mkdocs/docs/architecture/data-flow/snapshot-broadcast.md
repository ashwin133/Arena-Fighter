# Snapshot Broadcast

The game server broadcasts state snapshots to all connected clients at 20 Hz via the `RoomSnapshotBroadcaster`.

## Broadcast Flow

```mermaid
sequenceDiagram
    participant SB as SnapshotBroadcaster<br/>(20 Hz loop)
    participant State as RoomSession
    participant C1 as Client 1
    participant C2 as Client 2
    participant CN as Client N

    loop Every ~50ms
        SB->>State: Acquire lock
        SB->>State: Read players, projectiles,<br/>connections, round phase,<br/>clock, standings
        State-->>SB: Snapshot data
        SB->>SB: Release lock

        par Per-client snapshot construction
            SB->>SB: Build payload for Client 1<br/>(is_you=true for their player)
            SB->>SB: Build payload for Client 2
            SB->>SB: Build payload for Client N
        end

        par Parallel send
            SB->>C1: SNAPSHOT (personalized)
            SB->>C2: SNAPSHOT (personalized)
            SB->>CN: SNAPSHOT (personalized)
        end
    end
```

## Snapshot Construction Detail

```mermaid
sequenceDiagram
    participant SB as SnapshotBroadcaster
    participant State as RoomSession

    SB->>State: Lock state
    SB->>SB: Copy players list
    SB->>SB: Copy projectiles list
    SB->>SB: Copy connections map
    SB->>SB: Read tick, round, phase,<br/>phase_remaining, elapsed times
    SB->>SB: Read last_completed_round,<br/>last_round_top_players
    SB->>State: Release lock

    loop For each (player_id, websocket) in connections
        SB->>SB: Build SnapshotMessage
        Note over SB: - Set is_you=true for<br/>  matching player_id<br/>- Include all players<br/>- Include all projectiles<br/>- Attach combat config<br/>- Attach round metadata<br/>- Attach lobby metadata
        SB->>SB: model_dump() → dict
    end
```

## SNAPSHOT Message Schema

```json
{
  "type": "snapshot",
  "tick": 12345,
  "round": 3,
  "phase": "active",
  "phase_remaining_seconds": 42.5,
  "elapsed_seconds": 180.0,
  "round_elapsed_seconds": 17.5,
  "lobby_id": "lobby-2",
  "max_players": 8,
  "players": [
    {
      "id": "a1b2c3d4-...",
      "x": 500.0,
      "y": 300.0,
      "is_you": true,
      "gun_angle": 1.57,
      "score": 5
    }
  ],
  "projectiles": [
    {
      "id": 1,
      "owner_id": "a1b2c3d4-...",
      "x": 520.0,
      "y": 310.0
    }
  ],
  "combat": {
    "player_radius": 30.0,
    "gun_barrel_length": 60.0,
    "projectile_radius": 20.0
  },
  "last_completed_round": 2,
  "last_round_top_players": [
    { "player_id": "a1b2c3d4-...", "score": 12 }
  ]
}
```

## Personalization

Each client receives a personalized snapshot where their own player has `is_you: true`. All other players have `is_you: false`. This allows the client to identify and highlight the current player without maintaining client-side state mapping.

## Timing

- The broadcast loop runs independently from the simulation tick loop
- Broadcast interval: `1 / snapshot_hz` seconds (default 50ms at 20 Hz)
- The tick loop runs at 60 Hz, so approximately 3 simulation ticks occur between each snapshot
