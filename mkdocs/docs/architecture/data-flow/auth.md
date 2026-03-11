# Authentication Flow

User registration and login follow the same pattern, differing only in whether a new user row is created.

## Registration

```mermaid
sequenceDiagram
    participant C as Client (Browser)
    participant N as Nginx
    participant B as Backend
    participant DB as PostgreSQL

    C->>N: POST /api/auth/register<br/>{email, password}
    N->>B: proxy_pass
    B->>DB: SELECT user WHERE email = ?
    DB-->>B: null (no existing user)
    B->>B: Hash password (bcrypt)
    B->>DB: INSERT INTO users (id, email, password_hash)
    DB-->>B: new user row
    B->>B: Sign JWT access_token<br/>(sub=user_id, exp=60min)
    B-->>N: 201 {access_token, user: {id, email}}
    N-->>C: 201 {access_token, user}
    C->>C: Store access_token in memory
```

If the email already exists, the backend returns `400 Bad Request` with `"Email already registered"`.

## Login

```mermaid
sequenceDiagram
    participant C as Client (Browser)
    participant N as Nginx
    participant B as Backend
    participant DB as PostgreSQL

    C->>N: POST /api/auth/login<br/>{email, password}
    N->>B: proxy_pass
    B->>DB: SELECT user WHERE email = ?
    DB-->>B: user row
    B->>B: Verify password against hash
    B->>B: Sign JWT access_token<br/>(sub=user_id, exp=60min)
    B-->>N: 200 {access_token, user: {id, email}}
    N-->>C: 200 {access_token, user}
    C->>C: Store access_token in memory
```

If credentials are invalid, the backend returns `401 Unauthorized`.

## Token Format

The `access_token` is a JWT signed with `JWT_SECRET`:

```json
{
  "sub": "<user_id (UUID)>",
  "iat": 1700000000,
  "exp": 1700003600
}
```

- Algorithm: `HS256` (configurable via `JWT_ALGORITHM`)
- Expiry: 60 minutes (configurable via `ACCESS_TOKEN_EXP_MINUTES`)
- The token is stored in memory only (not localStorage) and sent as `Authorization: Bearer <token>`
