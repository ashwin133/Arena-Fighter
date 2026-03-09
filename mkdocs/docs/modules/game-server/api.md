# WebSocket Protocol

The game server communicates with clients via JSON messages over WebSocket.

## Connection Lifecycle

```mermaid
sequenceDiagram
    participant C as Client
    participant G as Game Server

    C->>G: WS Connect /ws
    G-->>C: Accept

    C->>G: HELLO
    G-->>C: WELCOME
    G-->>C: Initial SNAPSHOT

    loop Game session
        C->>G: INPUT (every ~50ms)
        G-->>C: SNAPSHOT (every ~50ms)
    end

    C->>G: Close
    G->>G: Unregister player
```

## Client → Server Messages

### HELLO

Sent once immediately after WebSocket connection.

```json
{
  "type": "hello",
  "run_id": "lobby-2",
  "token": "<game_token JWT>"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | Must be `"hello"` |
| `run_id` | string | Lobby/run identifier |
| `token` | string | Short-lived game token from `POST /api/runs` |

### INPUT

Sent at ~20 Hz during gameplay.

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
| `type` | string | Must be `"input"` |
| `seq` | int | Monotonically increasing sequence number |
| `move.x` | float | Horizontal intent `[-1, 1]` |
| `move.y` | float | Vertical intent `[-1, 1]` |
| `fire` | bool | Fire button state |

**Server-side validation**:

- `move.x` and `move.y` are clamped to `[-1, 1]`
- Move vector is normalized to unit circle if magnitude > 1
- Messages with `seq` <= last received seq are dropped
- Rate: >120 messages/sec triggers drops

## Server → Client Messages

### WELCOME

Sent once after successful HELLO validation.

```json
{
  "type": "welcome",
  "your_id": "a1b2c3d4-e5f6-...",
  "lobby_id": "lobby-2",
  "max_players": 8,
  "tick_hz": 60,
  "snapshot_hz": 20,
  "combat": {
    "player_radius": 30.0,
    "gun_barrel_length": 60.0,
    "projectile_radius": 4.0
  }
}
```

| Field | Type | Description |
|-------|------|-------------|
| `your_id` | string | The player's unique ID (from JWT `sub`) |
| `lobby_id` | string | Lobby identifier |
| `max_players` | int | Maximum players in this lobby |
| `tick_hz` | int | Server simulation rate |
| `snapshot_hz` | int | Snapshot broadcast rate |
| `combat` | object | Rendering dimensions for client |

### SNAPSHOT

Broadcast at 20 Hz to all connected clients.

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
    },
    {
      "id": "bot-1",
      "x": 800.0,
      "y": 600.0,
      "is_you": false,
      "gun_angle": 3.14,
      "score": 3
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
    "projectile_radius": 4.0
  },
  "last_completed_round": 2,
  "last_round_top_players": [
    { "player_id": "a1b2c3d4-...", "score": 12 }
  ]
}
```

#### Player Snapshot Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Player identifier |
| `x` | float | X position in arena |
| `y` | float | Y position in arena |
| `is_you` | bool | `true` for the receiving client's player |
| `gun_angle` | float | Gun direction in radians |
| `score` | int | Current round score |

#### Projectile Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | int | Projectile identifier |
| `owner_id` | string | Player who fired it |
| `x` | float | X position |
| `y` | float | Y position |

#### Round Lifecycle Fields

| Field | Type | Description |
|-------|------|-------------|
| `round` | int | Current round number (starts at 1) |
| `phase` | string | `waiting`, `active`, `round_end`, `countdown` |
| `phase_remaining_seconds` | float | Time left in current phase |
| `elapsed_seconds` | float | Total room elapsed time |
| `round_elapsed_seconds` | float | Time elapsed in current round |
| `last_completed_round` | int | Most recently completed round number |
| `last_round_top_players` | array | Top 5 standings from last completed round |

## Error Handling

All connection errors result in WebSocket close with code `1008 Policy Violation`:

| Condition | When |
|-----------|------|
| Handshake timeout | No HELLO within 5 seconds |
| Invalid HELLO format | Pydantic validation failure |
| Invalid/expired game token | JWT validation failure |
| Unknown run_id | Room not found |
| Lobby full | Max players reached, no bots to evict |

## Health Endpoint

The game server also exposes an HTTP health check:

```
GET /health → {"status": "ok", "service": "game_server"}
```
