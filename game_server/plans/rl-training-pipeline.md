# Plan: RL Training Pipeline

## Context

The strategy pattern refactor is complete — `BotControlStrategy` protocol, `HeuristicBotStrategy`, `Bot(Player)` subclass. Now we need a training pipeline where an RL agent plays against heuristic bots automatically at max speed, saves its model, and can resume from a saved model.

The game simulation is cleanly separated from networking: `PlayerSystem`, `ProjectileSystem`, `ScoreSystem`, `RoundSystem` are all synchronous methods. The only async parts are `RoomTicker._tick()` (uses `async with state.lock`) and `RoomState.__init__` (creates `asyncio.Lock()`). We build a synchronous runner that reuses all the game systems directly.

## Key design decisions

1. **RL agent is a `Player` (not `Bot`)** — `RoundSystem.maybe_start_round()` requires at least one non-bot player to start a round. The RL agent is created as `Player(is_bot=False)` and its strategy is called externally by the `TrainingRunner`, not by `BotSystem`.

2. **Synchronous `TrainingRunner`** — Mirrors the ~20 lines of tick orchestration from `RoomTicker._tick()` but without `asyncio`. Avoids modifying production code.

3. **`TrainingRoomState` subclass** — `RoomState.__init__()` creates `asyncio.Lock()` which requires an event loop. A training subclass skips the lock and WebSocket connections dict.

4. **Model-agnostic** — `model_io.py` uses `pickle` for save/load. `train.py` accepts any model object with `select_action(obs)` and `store_transition(...)` methods. No framework dependency yet.

5. **`RLBotStrategy`** — Implements `BotControlStrategy` for deploying a trained model in production lobbies. Not used during training (the runner manages the agent externally).

## New files (all under `game_server/training/`)

### 1. `training/config.py` — TrainingConfig

```python
@dataclass(frozen=True)
class TrainingConfig:
    tick_hz: int = 60
    dt: float = 1.0 / 60.0
    max_ticks_per_episode: int = 3600  # 60s at 60Hz
    num_episodes: int = 10_000
    opponent_difficulties: tuple[str, ...] = ("easy", "medium", "hard")
    arena_width: float = 2000.0
    arena_height: float = 2000.0
    model_save_path: str = "training/checkpoints/model.pkl"
    model_load_path: str | None = None
    log_interval_episodes: int = 100
```

### 2. `training/runner.py` — TrainingRunner + TrainingRoomState

**TrainingRoomState** — subclass of `RoomState` that skips `asyncio.Lock()`:

```python
class TrainingRoomState(RoomState):
    def __init__(self, max_players: int = 16) -> None:
        # Replicate parent init but skip lock and connections
        ...
        self.lock = None  # type: ignore
        self.connections = {}  # type: ignore
```

**TrainingRunner** — synchronous headless game loop:

```python
class TrainingRunner:
    def __init__(self, rl_player_id, opponent_strategies, arena, movement, combat, round_config, dt):
        # Creates TrainingRoomState, PlayerSystem, ProjectileSystem,
        # ScoreSystem, RoundSystem, BotSystem(strategies=opponent_strategies)
        # Spawns RL player as Player(is_bot=False) + opponent Bots

    def reset(self) -> BotWorldView:
        # Clear state, respawn all players, set phase to ACTIVE
        # Return observation for RL agent

    def step(self, action: BotControlOutput) -> tuple[BotWorldView, float, bool, dict]:
        # 1. Apply action to RL player's accel/fire
        # 2. Compute + apply opponent bot controls via BotSystem
        # 3. Advance simulation (player_system, projectile_system, tick++)
        # 4. Step round_system
        # 5. Return (observation, reward, done, info)
```

The tick logic mirrors `RoomTicker._tick()` (lines 106-129 of `ticker.py`):
- `clock.advance_elapsed(dt)`
- Apply RL agent action → `player.accel_x/y`, `player.fire_pressed`
- `bot_system.compute_bot_controls()` → apply to opponent bots
- If ACTIVE: `clock.advance_round(dt)`, `player_system.step_players()`, `projectile_system.update()`, `tick++`
- `round_system.step()`

Observation is a `BotWorldView` built from the RL player's perspective (same as what any bot strategy receives).

### 3. `training/rewards.py` — Reward computation

```python
def compute_step_reward(prev_score: int, curr_score: int) -> float:
    return float(curr_score - prev_score)
```

Simple score-delta reward. Kept separate so it's easy to iterate on reward shaping.

### 4. `training/rl_strategy.py` — RLBotStrategy for deployment

```python
class RLBotStrategy:
    def __init__(self, model, obs_builder) -> None:
        self._model = model
        self._obs_builder = obs_builder

    def decide(self, view: BotWorldView) -> BotControlOutput:
        obs = self._obs_builder(view)
        action = self._model.predict(obs)
        return BotControlOutput(move_x=action[0], move_y=action[1], fire=action[2] > 0.5)
```

Used to plug a trained model into `Bot(strategy=RLBotStrategy(model))` in `bot_configs.py`.

### 5. `training/model_io.py` — Save/Load

```python
def save_model(model: Any, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        pickle.dump(model, f)

def load_model(path: str) -> Any:
    with open(path, "rb") as f:
        return pickle.load(f)
```

### 6. `training/train.py` — Entry point

```
Usage:
    cd game_server
    python -m training.train
    python -m training.train --resume training/checkpoints/model.pkl
```

```python
def main():
    config = parse_args()
    model = load_model(config.model_load_path) if config.model_load_path else create_model()
    runner = build_runner(config)

    for episode in range(config.num_episodes):
        obs = runner.reset()
        done = False
        while not done:
            action = model.select_action(obs)
            obs, reward, done, info = runner.step(action)
            model.store_transition(...)
        model.learn()

    save_model(model, config.model_save_path)
```

### 7. `training/__init__.py` — empty

### 8. `pyproject.toml` — Add training deps + poe task

```toml
[dependency-groups]
training = ["numpy>=1.26"]

[tool.poe.tasks]
train = "python -m training.train"
```

## Data flow

```
train.py → TrainingRunner.reset()
                ├── Creates TrainingRoomState
                ├── Spawns RL Player (is_bot=False) + opponent Bots
                └── Returns initial BotWorldView

train.py → model.select_action(obs) → BotControlOutput

train.py → TrainingRunner.step(action)
                ├── Apply action to RL player
                ├── BotSystem.compute_bot_controls() for opponents
                ├── PlayerSystem.step_players()
                ├── ProjectileSystem.update()
                ├── RoundSystem.step()
                └── Returns (BotWorldView, reward, done, info)

train.py → save_model(model, path)
```

## Reused production systems

- `PlayerSystem` (`app/room/player_system.py`) — movement + gun rotation
- `ProjectileSystem` (`app/room/projectile_system.py`) — spawning, collision, scoring
- `ScoreSystem` (`app/room/score_system.py`) — hit scoring
- `RoundSystem` (`app/room/round_system.py`) — phase transitions
- `BotSystem` (`app/room/bot_system.py`) — opponent bot control
- `Arena`, `SpawnStrategy`, `RoomClock` — supporting infrastructure
- `MovementConfig`, `CombatConfig`, `RoundConfig` — game balance configs
- `BotWorldView`, `BotControlOutput`, `BotControlStrategy` — strategy pattern interface

## Files to create

1. `game_server/training/__init__.py`
2. `game_server/training/config.py`
3. `game_server/training/runner.py`
4. `game_server/training/rewards.py`
5. `game_server/training/rl_strategy.py`
6. `game_server/training/model_io.py`
7. `game_server/training/train.py`

## Files to modify

1. `game_server/pyproject.toml` — add training dependency group + poe task

## Verification

```bash
# Unit tests for training module
cd game_server && python -m pytest tests/unit/training/ -v

# Smoke test: run 10 episodes with a random-action stub model
cd game_server && python -m training.train --episodes 10 --save-path /tmp/test_model.pkl

# Verify model loads and resumes
cd game_server && python -m training.train --episodes 10 --resume /tmp/test_model.pkl --save-path /tmp/test_model_v2.pkl

# Existing tests still pass
cd game_server && uv run poe validate
```
