# Game Server Testing

## Running Tests

```bash
cd game_server

# Unit tests
uv run poe unit-tests

# Integration tests (requires Docker containers)
uv run poe integration-tests

# Full validation pipeline
uv run poe validate    # ruff format + ruff check + pyrefly + unit tests

# Single test
python -m pytest tests/unit/room/test_bot_system.py -v
```

## Test Structure

```
game_server/tests/
├── conftest.py                    # Shared fixtures (make_websocket, etc.)
├── unit/
│   ├── game_objects/
│   │   └── test_game_room.py      # GameRoom registration, lifecycle
│   ├── room/
│   │   ├── test_bot_system.py     # Bot spawning, control computation
│   │   ├── test_room_ticker.py    # Tick loop, subsystem execution order
│   │   ├── test_round_system.py   # Phase transitions, score batches
│   │   └── ...
│   └── test_settings.py           # Configuration loading
└── integration/
    └── ...
```

## Patterns

### WebSocket Mocking

Use `AsyncMock(spec=WebSocket)` for WebSocket test doubles. The shared `make_websocket` fixture in `conftest.py` provides consistent mocks:

```python
@pytest.fixture
def make_websocket():
    def _make():
        ws = AsyncMock(spec=WebSocket)
        ws.send_json = AsyncMock()
        ws.close = AsyncMock()
        return ws
    return _make
```

### Testing Subsystems in Isolation

Each subsystem (PlayerSystem, BotSystem, RoundSystem, etc.) is tested independently by constructing minimal `RoomState` instances:

```python
def test_round_starts_when_human_present():
    state = RoomState(run_id="test", max_players=4)
    state.players["p1"] = Player("p1", 0, 0)
    state.phase = RoundPhase.WAITING

    round_system.maybe_start_round(state)

    assert state.phase == RoundPhase.ACTIVE
```

### Testing the Tick Loop

`RoomTicker` tests verify the correct execution order of subsystems and that score batches are emitted at round transitions.

### Determinism

Tests use fixed `dt` values and deterministic initial state to ensure reproducible results. No real time delays are used in unit tests.
