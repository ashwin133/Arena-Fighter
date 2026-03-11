# Backend REST API Reference

Base URL: `http://localhost:8080/api` (via nginx) or `http://localhost:8000/api` (direct)

## Authentication

All authenticated endpoints require: `Authorization: Bearer <access_token>`

---

### `POST /api/auth/register`

Create a new user account.

=== "Request"
    ```json
    {
      "email": "player@example.com",
      "password": "securepassword"
    }
    ```

=== "Response 201"
    ```json
    {
      "access_token": "<JWT string>",
      "user": {
        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "email": "player@example.com"
      }
    }
    ```

=== "Error 400"
    ```json
    { "detail": "Email already registered" }
    ```

---

### `POST /api/auth/login`

Authenticate and receive an access token.

=== "Request"
    ```json
    {
      "email": "player@example.com",
      "password": "securepassword"
    }
    ```

=== "Response 200"
    ```json
    {
      "access_token": "<JWT string>",
      "user": {
        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "email": "player@example.com"
      }
    }
    ```

=== "Error 401"
    ```json
    { "detail": "Invalid credentials" }
    ```

---

### `GET /api/auth/me`

Get current user profile. **Requires auth.**

=== "Response 200"
    ```json
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "email": "player@example.com"
    }
    ```

---

## Runs & Lobbies

### `GET /api/runs/lobbies`

List available lobbies. **No auth required.**

=== "Response 200"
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

Create a run and get a game token. **Requires auth.**

=== "Request"
    ```json
    {
      "lobby_id": "lobby-2"
    }
    ```
    `lobby_id` is optional. Defaults to `lobby-1`.

=== "Response 201"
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

=== "Error 400"
    ```json
    { "detail": "Unknown lobby_id." }
    ```

---

## Scores

### `POST /api/scores/round`

Ingest round scores. **Service-authenticated.**

**Header**: `X-SERVICE-SECRET: <service_secret>`

=== "Request"
    ```json
    {
      "run_id": "lobby-2",
      "scores": [
        { "user_id": "a1b2c3d4-...", "score": 12 },
        { "user_id": "e5f6g7h8-...", "score": 8 }
      ]
    }
    ```

=== "Response 201"
    ```json
    { "saved_count": 2 }
    ```

=== "Error 401"
    ```json
    { "detail": "Invalid service secret" }
    ```

---

### `GET /api/scores/history`

Get score history for the authenticated user. **Requires auth.**

**Query**: `?limit=20` (1–100, default 20)

=== "Response 200"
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

=== "Response 200"
    ```json
    { "status": "ok" }
    ```
