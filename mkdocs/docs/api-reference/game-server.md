# Game Server WebSocket API Reference

Endpoint: `ws://localhost:8080/ws` (via nginx) or `ws://localhost:8001/ws` (direct)

## Connection Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant G as Game Server

    C->>G: WebSocket Connect
    C->>G: HELLO
    G-->>C: WELCOME
    G-->>C: SNAPSHOT (initial)
    loop Session
        C->>G: INPUT
        G-->>C: SNAPSHOT
    end
    C->>G: Close
```

---

## Client → Server

### HELLO

Sent once immediately after connection. Must arrive within 5 seconds.

```json
{
  "type": "hello",
  "run_id": "lobby-2",
  "token": "<game_token JWT>"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"hello"` | Yes | Message type discriminator |
| `run_id` | string | Yes | Target lobby ID |
| `token` | string | Yes | Game token from `POST /api/runs` |

**Error**: Connection closed with `1008` on invalid token, unknown lobby, or timeout.

---

### INPUT

Sent continuously during gameplay at ~20 Hz.

```json
{
  "type": "input",
  "seq": 42,
  "move": { "x": -0.707, "y": 0.707 },
  "fire": true
}
```

| Field | Type | Required | Range | Description |
|-------|------|----------|-------|-------------|
| `type` | `"input"` | Yes | — | Message type |
| `seq` | int | Yes | > 0 | Sequence number (monotonic) |
| `move.x` | float | Yes | [-1, 1] | Horizontal intent |
| `move.y` | float | Yes | [-1, 1] | Vertical intent |
| `fire` | bool | Yes | — | Fire button state |

**Validation**: Server clamps values, normalizes to unit circle, drops stale/excessive messages.

---

## Server → Client

### WELCOME

Sent once after successful HELLO validation.

```json
{
  "type": "welcome",
  "your_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "lobby_id": "lobby-2",
  "max_players": 8,
  "tick_hz": 60,
  "snapshot_hz": 20,
  "combat": {
    "player_radius": 30.0,
    "gun_barrel_length": 60.0,
    "projectile_radius": 20.0
  }
}
```

| Field | Type | Description |
|-------|------|-------------|
| `your_id` | string | Player ID (from JWT sub) |
| `lobby_id` | string | Lobby identifier |
| `max_players` | int | Lobby capacity |
| `tick_hz` | int | Server simulation rate |
| `snapshot_hz` | int | Broadcast rate |
| `combat.player_radius` | float | Player circle radius |
| `combat.gun_barrel_length` | float | Gun barrel offset |
| `combat.projectile_radius` | float | Bullet circle radius |

---

### SNAPSHOT

Broadcast at ~20 Hz to all connected clients.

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

#### Top-Level Fields

| Field | Type | Description |
|-------|------|-------------|
| `tick` | int | Simulation tick counter |
| `round` | int | Current round number (starts at 1) |
| `phase` | string | `waiting` / `active` / `round_end` / `countdown` |
| `phase_remaining_seconds` | float | Time left in current phase |
| `elapsed_seconds` | float | Total room elapsed time |
| `round_elapsed_seconds` | float | Current round elapsed time |
| `lobby_id` | string | Lobby identifier |
| `max_players` | int | Lobby capacity |
| `last_completed_round` | int | Most recently finished round |
| `last_round_top_players` | array | Top 5 standings from last round |

#### Player Object

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Player/bot identifier |
| `x` | float | X position in arena |
| `y` | float | Y position in arena |
| `is_you` | bool | `true` for the receiving client's player |
| `gun_angle` | float | Gun direction (radians) |
| `score` | int | Current round score |

#### Projectile Object

| Field | Type | Description |
|-------|------|-------------|
| `id` | int | Projectile identifier |
| `owner_id` | string | Shooter's player ID |
| `x` | float | X position |
| `y` | float | Y position |

#### Round Standing Object

| Field | Type | Description |
|-------|------|-------------|
| `player_id` | string | Player identifier |
| `score` | int | Final round score |

---

## Health (HTTP)

### `GET /health`

```json
{ "status": "ok", "service": "game_server" }
```

---

## Error Codes

| WebSocket Close Code | Meaning |
|---------------------|---------|
| `1008` | Policy violation (invalid token, unknown lobby, timeout, lobby full) |
| `1000` | Normal closure (client disconnect or session replacement) |
