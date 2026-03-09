# Backend API Reference

All endpoints are prefixed with `/api` and proxied through nginx.

## Authentication

### `POST /api/auth/register`

Create a new user account and return an access token.

**Request**:
```json
{
  "email": "player@example.com",
  "password": "securepassword"
}
```

**Response** `201`:
```json
{
  "access_token": "<JWT>",
  "user": {
    "id": "a1b2c3d4-...",
    "email": "player@example.com"
  }
}
```

**Errors**:

- `400` — Email already registered

---

### `POST /api/auth/login`

Authenticate an existing user.

**Request**:
```json
{
  "email": "player@example.com",
  "password": "securepassword"
}
```

**Response** `200`:
```json
{
  "access_token": "<JWT>",
  "user": {
    "id": "a1b2c3d4-...",
    "email": "player@example.com"
  }
}
```

**Errors**:

- `401` — Invalid credentials

---

### `GET /api/auth/me`

Return the current authenticated user's profile.

**Headers**: `Authorization: Bearer <access_token>`

**Response** `200`:
```json
{
  "id": "a1b2c3d4-...",
  "email": "player@example.com"
}
```

---

## Runs / Lobbies

### `GET /api/runs/lobbies`

Return the list of available lobbies.

**Response** `200`:
```json
{
  "lobbies": [
    { "lobby_id": "lobby-1", "label": "Lobby 1 (Duel Grounds)", "max_players": 4 },
    { "lobby_id": "lobby-2", "label": "Lobby 2 (Skirmish)", "max_players": 8 },
    { "lobby_id": "lobby-3", "label": "Lobby 3 (Mayhem)", "max_players": 12 }
  ]
}
```

---

### `POST /api/runs`

Create a run and receive a game token for WebSocket connection.

**Headers**: `Authorization: Bearer <access_token>`

**Request** (optional body):
```json
{
  "lobby_id": "lobby-2"
}
```

If `lobby_id` is omitted, the server uses the default lobby (`lobby-1`).

**Response** `201`:
```json
{
  "run_id": "lobby-2",
  "lobby_id": "lobby-2",
  "max_players": 8,
  "ws_path": "/ws",
  "game_token": "<short-lived JWT>",
  "expires_in": 60
}
```

**Errors**:

- `400` — Unknown lobby_id
- `401` — Not authenticated

---

## Scores

### `POST /api/scores/round`

Ingest round-end scores from the game server. **Service-authenticated** (not user-authenticated).

**Headers**: `X-SERVICE-SECRET: <service_secret>`

**Request**:
```json
{
  "run_id": "lobby-2",
  "scores": [
    { "user_id": "a1b2c3d4-...", "score": 12 },
    { "user_id": "e5f6g7h8-...", "score": 8 }
  ]
}
```

**Response** `201`:
```json
{
  "saved_count": 2
}
```

**Errors**:

- `401` — Invalid service secret

---

### `GET /api/scores/history`

Return the authenticated user's historical round scores.

**Headers**: `Authorization: Bearer <access_token>`

**Query Parameters**:

| Param | Type | Default | Range | Description |
|-------|------|---------|-------|-------------|
| `limit` | int | 20 | 1–100 | Max scores to return |

**Response** `200`:
```json
{
  "scores": [
    {
      "run_id": "lobby-2",
      "score": 12,
      "recorded_at": "2026-03-01T12:00:00Z"
    }
  ]
}
```

---

## Health

### `GET /api/health`

Health check endpoint.

**Response** `200`:
```json
{
  "status": "ok"
}
```
