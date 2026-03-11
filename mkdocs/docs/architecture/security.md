# Security

Arena Fighter uses a layered security model with dual JWT tokens, service-to-service authentication, and server-authoritative input validation.

## Authentication Architecture

```mermaid
graph LR
    subgraph "Token Types"
        AT["Access Token<br/>~60 min TTL<br/>REST API auth"]
        GT["Game Token<br/>~60 sec TTL<br/>WS handshake only"]
    end

    subgraph "Auth Headers"
        Bearer["Authorization: Bearer<br/>(client → backend)"]
        ServiceH["X-SERVICE-SECRET<br/>(game_server → backend)"]
    end

    AT -->|used in| Bearer
    GT -->|sent in| HELLO["WS HELLO message"]
    ServiceH -->|validated against| ENV["SERVICE_SECRET env var"]
```

## Dual JWT Token System

### Access Token

| Property | Value |
|----------|-------|
| Purpose | Authenticate REST API requests |
| Issuer | Backend (`POST /api/auth/login`, `/register`) |
| TTL | 60 minutes (configurable: `ACCESS_TOKEN_EXP_MINUTES`) |
| Payload | `{sub: user_id, iat, exp}` |
| Transport | `Authorization: Bearer <token>` header |
| Storage | In-memory only (not localStorage) |

### Game Token

| Property | Value |
|----------|-------|
| Purpose | Authorize a single WebSocket handshake |
| Issuer | Backend (`POST /api/runs`) |
| TTL | 60 seconds (configurable: `GAME_TOKEN_EXP_SECONDS`) |
| Payload | `{sub: user_id, run_id: lobby_id, iat, exp}` |
| Transport | Inside WS HELLO message body |
| Validation | Game server validates locally using shared `JWT_SECRET` |

Both tokens use `HS256` by default (configurable via `JWT_ALGORITHM`). The `JWT_SECRET` must be identical across backend and game server.

## Service-to-Service Authentication

The game server authenticates to the backend using a shared secret:

```
POST /api/scores/round
X-SERVICE-SECRET: <value from SERVICE_SECRET env var>
```

The backend validates this header against its own `SERVICE_SECRET` environment variable. If the values do not match, the request is rejected with `401 Unauthorized`.

!!! warning "Secret Management"
    `JWT_SECRET` and `SERVICE_SECRET` must be kept out of the repository. Use environment variables via `.env` files (not committed) or a secrets manager in production.

## Input Validation

All client inputs are validated and clamped server-side:

| Validation | Rule |
|-----------|------|
| Move vector | `x` and `y` clamped to `[-1, 1]`, normalized to unit circle |
| Sequence number | Must be > last received seq (stale inputs dropped) |
| Rate limiting | Inputs exceeding ~120 messages/sec are dropped |
| NaN/Inf rejection | Non-finite numeric values are rejected |
| Message type | Only `hello` and `input` message types are accepted |

## Transport Security

| Environment | Protocol | Notes |
|-------------|----------|-------|
| Local dev | `ws://`, `http://` | Acceptable for development |
| Production | `wss://`, `https://` | TLS termination at nginx or load balancer |

## Handshake Security

The WebSocket handshake includes a 5-second timeout (`CLIENT_HANDSHAKE_TIMEOUT_SECONDS`). If the client does not send a valid HELLO message within this window, the connection is closed with code `1008 Policy Violation`.
