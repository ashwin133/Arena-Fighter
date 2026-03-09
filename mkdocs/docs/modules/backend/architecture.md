# Backend Architecture

## Layer Diagram

```mermaid
graph TB
    subgraph "HTTP Layer"
        Routes["Routes<br/>(auth, runs, scores, health)"]
    end

    subgraph "Business Logic"
        Auth["Auth Module<br/>(Encrypter, JwtHandler,<br/>UserAuthenticator)"]
        Schemas["Pydantic Schemas<br/>(request/response validation)"]
    end

    subgraph "Data Access"
        Models["SQLAlchemy Models<br/>(User, PlayerScore)"]
        DB["Async Session Factory<br/>(asyncpg)"]
    end

    subgraph "Configuration"
        Settings["Settings<br/>(pydantic-settings)"]
    end

    Routes --> Auth
    Routes --> Schemas
    Routes --> Models
    Routes --> DB
    Auth --> Settings
    DB --> Settings
```

## Request Lifecycle

```mermaid
sequenceDiagram
    participant C as Client
    participant R as FastAPI Router
    participant D as Depends()
    participant A as UserAuthenticator
    participant DB as AsyncSession
    participant M as SQLAlchemy Model

    C->>R: HTTP Request
    R->>D: Resolve dependencies

    alt Authenticated endpoint
        D->>A: get_current_user()
        A->>A: Extract Bearer token
        A->>A: Decode JWT
        A->>DB: SELECT user by id
        DB->>M: Query
        M-->>DB: User row
        DB-->>A: User object
        A-->>D: User
    end

    D->>DB: get_db() → AsyncSession
    DB-->>D: session

    R->>R: Execute route handler
    R->>DB: Query / insert
    R-->>C: JSON response
```

## Module Interactions

The backend has no runtime dependency on the game server. It is called by:

1. **Client** — For authentication and run creation
2. **Game Server** — For score persistence (via `X-SERVICE-SECRET`)

The backend issues game tokens but never connects to the game server. Token validation happens locally on the game server using the shared `JWT_SECRET`.
