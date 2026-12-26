# WebSocket Handshake

After obtaining a `game_token` from run creation, the client opens a WebSocket and authenticates.

## Sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant N as Nginx
    participant G as Game Server
    participant Room as GameRoom

    C->>N: WS Upgrade /ws
    N->>G: Proxy WS (Upgrade headers)
    G->>G: Accept WebSocket connection
    G->>G: Start handshake timeout (5s)

    C->>G: HELLO {type: "hello", run_id, token}
    G->>G: Validate game_token JWT
    alt Invalid or expired token
        G-->>C: Close 1008 (Policy Violation)
    end
    G->>G: Extract player_id from token.sub
    G->>Room: Look up room by run_id

    alt Room not found
        G-->>C: Close 1008
    end

    G->>Room: register(run_id, player_id, websocket)

    alt Lobby full (no bots to evict)
        Room-->>G: RoomFullError
        G-->>C: Close 1008
    end

    alt Lobby full but has bots
        Room->>Room: Evict one bot
        Room->>Room: Spawn human player
    end

    alt Reconnecting player
        Room->>Room: Replace WebSocket,<br/>keep player state
    end

    G-->>C: WELCOME {your_id, lobby_id, max_players,<br/>tick_hz, snapshot_hz, combat}
    G-->>C: Initial SNAPSHOT (current state)

    Note over C,G: Handshake complete.<br/>Client begins INPUT loop.
```

## HELLO Message

```json
{
  "type": "hello",
  "run_id": "lobby-2",
  "token": "<game_token JWT>"
}
```

## WELCOME Message

```json
{
  "type": "welcome",
  "your_id": "a1b2c3d4-...",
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

## Reconnection Handling

If a player reconnects with the same `player_id`:

1. The previous WebSocket is closed with code `1000`
2. The player's position, score, and velocity are preserved
3. Input state (acceleration, fire) is reset
4. A new WELCOME and initial SNAPSHOT are sent

This prevents stale disconnects from evicting active sessions.
