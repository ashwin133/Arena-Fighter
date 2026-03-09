# Round Lifecycle

The game server manages rounds through a phase state machine. Rounds are 60-second timed matches with intermission periods between them.

## Phase State Machine

```mermaid
statediagram-v2
    [*] --> WAITING
    WAITING --> ACTIVE: Human player connects
    ACTIVE --> ROUND_END: Round timer expires (60s)
    ROUND_END --> COUNTDOWN: Ack period expires (3s)
    COUNTDOWN --> ACTIVE: Countdown expires (10s)<br/>& human present
    COUNTDOWN --> WAITING: No humans present

    ACTIVE --> WAITING: All players leave
    ROUND_END --> WAITING: All players leave
    COUNTDOWN --> WAITING: All players leave
```

## Detailed Phase Transitions

```mermaid
sequenceDiagram
    participant RS as RoundSystem
    participant State as RoomState
    participant Clock as RoomClock
    participant SS as ScoreSystem
    participant Reporter as ScoreReporter

    Note over RS,Reporter: Phase: WAITING
    RS->>State: Check for human players
    alt At least one human connected
        RS->>State: phase = ACTIVE
        RS->>Clock: reset_round()
    end

    Note over RS,Reporter: Phase: ACTIVE (60 seconds)
    loop Each tick
        RS->>Clock: Check round_elapsed >= 60s
    end

    Note over RS,Reporter: Round timer expires
    RS->>State: phase = ROUND_END
    RS->>State: phase_remaining = 3.0s
    RS->>State: last_completed_round = round
    RS->>State: Capture top 5 player standings
    RS->>RS: Build RoundScoreBatch<br/>(human players only)
    RS-->>Reporter: submit(score_batch)
    Reporter->>Reporter: asyncio.create_task(_send)

    Note over RS,Reporter: Phase: ROUND_END (3 seconds)
    loop Each tick
        RS->>State: Decrement phase_remaining
    end
    RS->>State: phase = COUNTDOWN
    RS->>State: phase_remaining = 10.0s

    Note over RS,Reporter: Phase: COUNTDOWN (10 seconds)
    loop Each tick
        RS->>State: Decrement phase_remaining
    end
    RS->>State: Increment round number
    RS->>State: Reset all player positions
    RS->>State: Reset all player scores to 0
    RS->>State: Clear all projectiles
    RS->>Clock: reset_round()

    alt Humans still present
        RS->>State: phase = ACTIVE
    else No humans
        RS->>State: phase = WAITING
    end
```

## Phase Details

| Phase | Duration | Simulation | Snapshot Shows |
|-------|----------|------------|----------------|
| `waiting` | Indefinite | Paused | "Waiting for players" |
| `active` | 60s (configurable) | Running | Live gameplay |
| `round_end` | 3s (configurable) | Paused | Top 5 standings |
| `countdown` | 10s (configurable) | Paused | Countdown timer + standings |

## What Happens During Each Phase

**WAITING**: No simulation runs. Bots are synced but idle. The phase transitions to ACTIVE as soon as one human player connects.

**ACTIVE**: Full simulation runs — player movement, projectile physics, collision detection, scoring. The round clock counts up toward `round_length_seconds`.

**ROUND_END**: Simulation pauses. The server captures final standings, emits a score batch to the backend for persistence, and shows results for `round_end_ack_seconds`.

**COUNTDOWN**: Simulation remains paused. Players see a countdown timer. At expiry, all players respawn at deterministic positions, scores reset to 0, projectiles are cleared, and a new ACTIVE round begins.

## Score Batch at Round End

Only human player scores are included in the batch sent to the backend. Bot scores are excluded to avoid writing non-user IDs to the `player_scores` table.

```json
{
  "run_id": "lobby-2",
  "scores": [
    { "user_id": "a1b2c3d4-...", "score": 12 },
    { "user_id": "e5f6g7h8-...", "score": 8 }
  ]
}
```
