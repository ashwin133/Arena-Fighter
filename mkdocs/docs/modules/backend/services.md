# Backend Services

## Auth Module

### Encrypter

`app/auth/encrypter.py`

- `Encrypter.hash_password(password) → str` — bcrypt hash
- `Encrypter.verify_password(password, hash) → bool` — bcrypt verify

### JwtHandler

`app/auth/encrypter.py`

- `JwtHandler.create_access_token(user_id) → str` — Sign a long-lived access token
- `JwtHandler.create_game_token(user_id, run_id) → str` — Sign a short-lived game token scoped to a lobby
- `JwtHandler.decode_token(token) → dict` — Decode and validate a JWT

### UserAuthenticator

`app/auth/user_authenticators.py`

- `get_user_by_email(db, email) → User | None` — Look up user by email
- `authenticate_user_login(db, payload) → User` — Verify credentials, raise `InvalidCredentialError` on failure
- `get_current_user(token, db) → User` — FastAPI dependency that extracts and validates the Bearer token

## Auth Flow (Internal)

```mermaid
sequenceDiagram
    participant Route as auth.py route
    participant UA as UserAuthenticator
    participant Enc as Encrypter
    participant JWT as JwtHandler
    participant DB as AsyncSession

    Note over Route: POST /api/auth/login
    Route->>UA: authenticate_user_login(db, payload)
    UA->>DB: SELECT user WHERE email = ?
    DB-->>UA: user row
    UA->>Enc: verify_password(payload.password, user.password_hash)
    Enc-->>UA: True
    UA-->>Route: User object

    Route->>JWT: create_access_token(user.id)
    JWT-->>Route: access_token string
    Route-->>Route: Return TokenResponse
```

## Score Ingestion

The `POST /api/scores/round` endpoint:

1. Validates `X-SERVICE-SECRET` header against `settings.service_secret`
2. Creates `PlayerScore` ORM objects for each item in the batch
3. Bulk inserts via `db.add_all(rows)` and commits

This is a simple write-through pattern with no deduplication — each round submission creates new rows.

## Lobby Management

Lobbies are defined as static constants in `app/routes/runs.py`:

```python
LOBBIES = {
    "lobby-1": LobbyDefinition(lobby_id="lobby-1", label="Lobby 1 (Duel Grounds)", max_players=4),
    "lobby-2": LobbyDefinition(lobby_id="lobby-2", label="Lobby 2 (Skirmish)", max_players=8),
    "lobby-3": LobbyDefinition(lobby_id="lobby-3", label="Lobby 3 (Mayhem)", max_players=12),
}
```

There is no database-backed lobby persistence. The `run_id` returned from `POST /api/runs` is the lobby ID itself.
