# Game Server

The game server is an authoritative WebSocket simulation that runs at 60 Hz. It manages player movement, projectile physics, bot AI, round lifecycle, and snapshot broadcasting.

## Responsibilities

- **Authoritative simulation**: Fixed 60 Hz physics loop (movement, projectiles, collisions)
- **WebSocket protocol**: HELLO/WELCOME handshake, INPUT reception, SNAPSHOT broadcast
- **Bot AI**: Per-lobby bot strategies with configurable difficulty levels
- **Round lifecycle**: Phase machine (waiting → active → round_end → countdown)
- **Score reporting**: Asynchronous POST to backend at round end
- **Multi-lobby**: One `GameRoom` per lobby, each with independent state

## Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | FastAPI app, WebSocket endpoint, room lifecycle |
| `app/game_objects/room.py` | `GameRoom` facade composing all subsystems |
| `app/game_objects/player.py` | `Player` and `Bot` entities |
| `app/room/ticker.py` | Multiplayer scheduling and score reporting |
| `app/room/simulation.py` | Shared tick for live play and RL |
| `app/room/session.py` | Lobby connections, locking and queued controls |
| `app/room/actions.py` | Shared fighter input |
| `app/room/snapshots.py` | `RoomSnapshotBroadcaster` — 20 Hz broadcasts |
| `app/room/bot_system.py` | Bot spawning and control computation |
| `app/room/bot_models.py` | `BotControlStrategy` protocol, data models |
| `app/room/bot_strategies.py` | Concrete strategy implementations |
| `app/room/bot_configs.py` | Per-lobby bot configuration |
| `app/room/round_system.py` | Round phase transitions |
| `app/room/player_system.py` | Player physics stepping |
| `app/room/projectile_system.py` | Projectile movement and collision |
| `app/room/score_system.py` | Hit scoring logic |
| `app/room/round_score_reporter.py` | Async score POST to backend |
| `app/room/state.py` | `GameState` shared mutable state |
| `app/room/config.py` | `MovementConfig`, `CombatConfig`, `RoundConfig` |
| `app/settings.py` | `GameServerSettings` top-level config |
| `app/protocol.py` | Pydantic message schemas |
| `app/tokens.py` | `GameTokenValidator` JWT validation |

## Quick Reference

```bash
cd game_server

# Dev server
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

# Unit tests
uv run poe unit-tests

# Full validation
uv run poe validate
```

## Further Reading

- [Architecture](architecture.md) — Subsystem composition and tick loop
- [WebSocket Protocol](api.md) — Message schemas and sequences
- [Services](services.md) — PlayerSystem, BotSystem, RoundSystem, etc.
- [Configuration](configuration.md) — All environment variables
- [Testing](testing.md) — Test patterns and fixtures
