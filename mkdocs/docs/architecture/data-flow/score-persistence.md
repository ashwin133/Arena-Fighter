# Score Persistence

At the end of each round, the game server asynchronously posts player scores to the backend for permanent storage.

## Flow

```mermaid
sequenceDiagram
    participant T as RoomTicker
    participant RS as RoundSystem
    participant Rep as BackendRoundScoreReporter
    participant Loop as asyncio Event Loop
    participant B as Backend API
    participant DB as PostgreSQL

    T->>RS: step(state, dt)
    RS->>RS: Round timer expired
    RS->>RS: Build RoundScoreBatch<br/>(human players only, exclude bots)
    RS-->>T: RoundScoreBatch

    Note over T: Tick lock released

    T->>Rep: submit(batch)
    Rep->>Loop: asyncio.create_task(_send)
    Note over Rep,Loop: Fire-and-forget:<br/>does not block tick loop

    Loop->>Rep: Execute _send()
    Rep->>Rep: JSON-encode batch
    Rep->>B: POST /api/scores/round<br/>X-SERVICE-SECRET: <secret><br/>{run_id, scores: [{user_id, score}]}

    B->>B: Validate X-SERVICE-SECRET
    alt Invalid secret
        B-->>Rep: 401 Unauthorized
        Rep->>Rep: Log error (non-fatal)
    end

    B->>DB: INSERT INTO player_scores<br/>(user_id, run_id, score)
    DB-->>B: OK
    B-->>Rep: 201 {saved_count: 2}
    Rep->>Rep: Log success
```

## Reporter Architecture

The `BackendRoundScoreReporter` uses `asyncio.create_task` to submit scores without blocking the simulation loop:

```mermaid
classDiagram
    class RoundScoreReporter {
        <<abstract>>
        +submit(batch) void
        +close() async void
    }
    class BackendRoundScoreReporter {
        -_backend_base_url: str
        -_service_secret: str
        -_timeout_seconds: float
        -_tasks: set~Task~
        +submit(batch) void
        +close() async void
        -_send(batch) async void
    }
    class NoOpRoundScoreReporter {
        +submit(batch) void
        +close() async void
    }

    RoundScoreReporter <|-- BackendRoundScoreReporter
    RoundScoreReporter <|-- NoOpRoundScoreReporter
```

- **BackendRoundScoreReporter**: Used in production. Posts scores via HTTP with a 2-second timeout.
- **NoOpRoundScoreReporter**: Used in tests or when score persistence is not configured. Silently discards batches.

## Error Handling

Score reporting is intentionally fire-and-forget:

- HTTP errors are logged but do not crash the simulation
- The reporter tracks outstanding tasks via `self._tasks` and cleans up via `add_done_callback`
- On room shutdown, `close()` awaits all pending tasks
- Timeout: 2 seconds per request (configurable)

## Backend Ingestion

The backend endpoint `POST /api/scores/round`:

1. Validates the `X-SERVICE-SECRET` header against the configured `SERVICE_SECRET`
2. Creates a `PlayerScore` row for each item in the batch
3. Returns `201 {saved_count: N}`

Players can retrieve their score history via `GET /api/scores/history?limit=20` (authenticated).
