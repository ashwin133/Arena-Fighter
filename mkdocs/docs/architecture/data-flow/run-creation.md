# Run Creation Flow

When a player clicks "Play", the client creates a run tied to a selected lobby. The backend issues a short-lived game token used for the WebSocket handshake.

## Sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant N as Nginx
    participant B as Backend

    Note over C: User selects lobby from dropdown
    C->>N: POST /api/runs<br/>Authorization: Bearer <access_token><br/>{lobby_id: "lobby-2"}
    N->>B: proxy_pass

    B->>B: Validate access_token JWT
    B->>B: Look up lobby definition
    alt Unknown lobby_id
        B-->>N: 400 {detail: "Unknown lobby_id."}
        N-->>C: 400 error
    end
    B->>B: Sign game_token JWT<br/>(sub=user_id, run_id=lobby_id, exp=60s)
    B-->>N: 201 RunCreateResponse
    N-->>C: 201 {run_id, lobby_id, max_players, ws_path, game_token, expires_in}

    Note over C: Client now has game_token<br/>valid for ~60 seconds
    C->>C: Open WebSocket to ws_path
```

## Lobby Definitions

The backend serves three static lobbies:

| Lobby ID | Label | Max Players |
|----------|-------|-------------|
| `lobby-1` | Lobby 1 (Duel Grounds) | 4 |
| `lobby-2` | Lobby 2 (Skirmish) | 8 |
| `lobby-3` | Lobby 3 (Mayhem) | 12 |

The client fetches these via `GET /api/runs/lobbies` and renders a selector dropdown.

## Game Token

The `game_token` is a short-lived JWT (default 60 seconds):

```json
{
  "sub": "<user_id>",
  "run_id": "<lobby_id>",
  "iat": 1700000000,
  "exp": 1700000060
}
```

This token is single-purpose: it authorizes exactly one WebSocket handshake to the specified lobby.
