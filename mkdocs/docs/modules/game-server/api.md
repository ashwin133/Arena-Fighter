# WebSocket Protocol

The game server communicates with clients via JSON messages over a single WebSocket connection.

For the full protocol reference with message schemas, see the [Game Server API Reference](../../api-reference/game-server.md).

## Message Summary

### Client → Server

| Message | When | Description |
|---------|------|-------------|
| `HELLO` | Once, after connect | Sends `run_id` and `game_token` for authentication |
| `INPUT` | ~20 Hz during gameplay | Sends `{seq, move: {x, y}, fire}` intent |

### Server → Client

| Message | When | Description |
|---------|------|-------------|
| `WELCOME` | Once, after HELLO | Returns `your_id`, lobby config, combat dimensions |
| `SNAPSHOT` | 20 Hz broadcast | Full game state: players, projectiles, round phase |

## Connection Lifecycle

```mermaid
sequenceDiagram
    participant C as Client
    participant G as Game Server

    C->>G: WS Connect /ws
    G-->>C: Accept
    C->>G: HELLO {run_id, token}
    G-->>C: WELCOME {your_id, lobby_id, ...}

    loop Game session
        C->>G: INPUT (every ~50ms)
        G-->>C: SNAPSHOT (every ~50ms)
    end

    C->>G: Close
    G->>G: Unregister player
```
