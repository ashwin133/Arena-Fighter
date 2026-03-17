# Plan: RL Training Pipeline

## 1. Context

The strategy pattern refactor is complete:

- `BotControlStrategy` ABC defines the `decide(view: BotWorldView) -> BotControlOutput` interface
- `HeuristicBotStrategy` implements the existing difficulty-based bot logic
- `Bot(Player)` subclass holds a strategy reference and `is_bot=True`

This plan covers **two modes** of operation:

| Mode | Purpose | Speed | Network |
|------|---------|-------|---------|
| **Headless training** | Fast RL training loop (no rendering, no async) | Max speed (~10k+ steps/sec) | None |
| **Live visualization** | Watch a trained agent play in a real lobby via browser | Real-time (60 Hz server tick) | WebSocket client |

**RL approach**: Raw PyTorch PPO implementation now, designed so the training loop can be swapped to Stable Baselines 3 later by wrapping the runner in a Gymnasium `Env`.

---

## 2. Design Decisions

### 2.1 RL agent is a `Player` (not `Bot`)

`RoundSystem.maybe_start_round()` requires at least one non-bot player (`is_bot=False`) to transition from WAITING → ACTIVE. The RL agent is created as `Player(is_bot=False)` so rounds start naturally. Its actions are applied externally by the `TrainingRunner`, not by `BotSystem`.

### 2.2 Synchronous `TrainingRunner`

Mirrors the ~20 lines of tick orchestration from `RoomTicker._tick()` but without `asyncio`. No event loop, no locks, no WebSocket broadcasts. This avoids modifying any production code.

### 2.3 `TrainingRoomState` subclass

`RoomState.__init__()` creates an `asyncio.Lock()` which requires a running event loop. `TrainingRoomState` skips the lock and WebSocket connections dict entirely.

### 2.4 Structured feature observation (not pixels)

The observation is a fixed-size feature vector built from `BotWorldView` — positions, angles, distances. No screen capture, no CNN. This keeps training fast and the policy network small.

### 2.5 Continuous action space

Three floats from the policy network:
- `move_x` ∈ [-1, 1] (tanh)
- `move_y` ∈ [-1, 1] (tanh)
- `fire_prob` ∈ [0, 1] (sigmoid, threshold at 0.5)

This maps directly to `BotControlOutput(move_x, move_y, fire)`.

### 2.6 PPO with raw PyTorch — swap to SB3 later

We implement PPO from scratch in PyTorch so we understand every detail. The `TrainingRunner` exposes a Gymnasium-compatible `reset()/step()` interface, so migrating to SB3 is a one-file change (see §8).

### 2.7 Visualizer is a pure external WebSocket client

The visualization mode connects to a running game server as a normal player — no production code changes needed. It authenticates via HTTP, opens a WebSocket, receives SNAPSHOTs, runs the trained policy, and sends INPUT messages. The browser client sees the agent as another player in the lobby.

---

## 3. Architecture Diagrams

### 3.1 Class Diagram

```mermaid
classDiagram
    direction TB

    class BotControlStrategy {
        <<ABC>>
        +decide(view: BotWorldView) BotControlOutput
    }

    class HeuristicBotStrategy {
        -difficulty: str
        +decide(view: BotWorldView) BotControlOutput
    }

    class RLBotStrategy {
        -policy_net: nn.Module
        -obs_builder: ObservationBuilder
        +decide(view: BotWorldView) BotControlOutput
    }

    BotControlStrategy <|-- HeuristicBotStrategy
    BotControlStrategy <|-- RLBotStrategy

    class TrainingConfig {
        +tick_hz: int
        +dt: float
        +max_ticks_per_episode: int
        +num_episodes: int
        +opponent_difficulties: tuple
        +arena_width: float
        +arena_height: float
        +model_save_path: str
        +model_load_path: str | None
        +log_interval_episodes: int
        +lr: float
        +gamma: float
        +clip_epsilon: float
        +epochs_per_update: int
        +batch_size: int
    }

    class TrainingRoomState {
        +lock: None
        +connections: dict
    }

    class RoomState {
        +players: dict
        +projectiles: list
        +clock: RoomClock
        +phase: RoundPhase
    }

    RoomState <|-- TrainingRoomState

    class TrainingRunner {
        -state: TrainingRoomState
        -player_system: PlayerSystem
        -projectile_system: ProjectileSystem
        -bot_system: BotSystem
        -round_system: RoundSystem
        -score_system: ScoreSystem
        -rl_player_id: str
        +reset() ndarray
        +step(action: ndarray) tuple[ndarray, float, bool, dict]
    }

    TrainingRunner --> TrainingRoomState
    TrainingRunner --> PlayerSystem
    TrainingRunner --> ProjectileSystem
    TrainingRunner --> BotSystem
    TrainingRunner --> RoundSystem
    TrainingRunner --> ScoreSystem

    class PPOAgent {
        -policy_net: nn.Module
        -value_net: nn.Module
        -optimizer: Adam
        -memory: list
        +select_action(obs: ndarray) ndarray
        +store_transition(obs, action, reward, done)
        +learn() dict
        +save(path: str)
        +load(path: str)
    }

    class ObservationBuilder {
        -max_opponents: int
        -arena_width: float
        -arena_height: float
        +obs_dim: int
        +build(view: BotWorldView) ndarray
    }

    RLBotStrategy --> PPOAgent
    RLBotStrategy --> ObservationBuilder

    class GameServerAuth {
        +login(base_url, username, password) str
        +create_run(base_url, token, lobby_id) dict
    }

    class VisualizationClient {
        -auth: GameServerAuth
        -strategy: RLBotStrategy
        +connect(ws_url: str)
        +run_loop()
    }

    VisualizationClient --> GameServerAuth
    VisualizationClient --> RLBotStrategy

    class snapshot_adapter {
        <<module>>
        +snapshot_to_world_view(snapshot, player_id) BotWorldView
        +control_output_to_input(output, seq) dict
    }

    VisualizationClient --> snapshot_adapter

    class BotWorldView {
        +own_x: float
        +own_y: float
        +own_gun_angle: float
        +opponents: list[BotPlayerView]
        +tick: int
        +phase: str
    }

    class BotControlOutput {
        +move_x: float
        +move_y: float
        +fire: bool
    }

    class BotPlayerView {
        +x: float
        +y: float
        +gun_angle: float
        +distance: float
    }
```

### 3.2 Sequence Diagram: Headless Training Episode

```mermaid
sequenceDiagram
    participant T as train.py
    participant A as PPOAgent
    participant R as TrainingRunner
    participant BS as BotSystem
    participant PS as PlayerSystem
    participant PrS as ProjectileSystem
    participant RS as RoundSystem

    T->>R: reset()
    R-->>T: obs (ndarray)

    loop Each tick until done
        T->>A: select_action(obs)
        A-->>T: action (ndarray)

        T->>R: step(action)
        R->>R: apply action to RL player (accel_x/y, fire_pressed)
        R->>BS: compute_bot_controls()
        BS-->>R: opponent actions applied
        R->>PS: step_players(dt)
        R->>PrS: update(dt)
        R->>RS: step()
        R->>R: compute reward + build observation
        R-->>T: (obs, reward, done, info)

        T->>A: store_transition(obs, action, reward, done)
    end

    T->>A: learn()
    A-->>T: loss_dict
```

### 3.3 Sequence Diagram: Live Visualization

```mermaid
sequenceDiagram
    participant V as visualize.py
    participant Auth as GameServerAuth
    participant API as Backend API
    participant WS as Game Server WS
    participant Strat as RLBotStrategy
    participant Browser as Browser Client

    V->>Auth: login(base_url, user, pass)
    Auth->>API: POST /api/auth/login
    API-->>Auth: access_token
    Auth-->>V: access_token

    V->>Auth: create_run(base_url, token, lobby_id)
    Auth->>API: POST /api/runs
    API-->>Auth: {run_id, ws_path, game_token}
    Auth-->>V: run config

    V->>WS: WebSocket connect
    V->>WS: HELLO {run_id, token}
    WS-->>V: WELCOME

    loop Real-time game loop
        WS-->>V: SNAPSHOT
        V->>V: snapshot_to_world_view(snapshot, player_id)
        V->>Strat: decide(world_view)
        Strat-->>V: BotControlOutput
        V->>V: control_output_to_input(output, seq)
        V->>WS: INPUT {seq, move, fire}
    end

    Note over Browser,WS: Browser sees the RL agent<br/>as another player in the lobby
```

### 3.4 State Diagram: Round Lifecycle

```mermaid
stateDiagram-v2
    [*] --> WAITING

    WAITING --> ACTIVE : ≥1 non-bot player present
    ACTIVE --> ROUND_END : round timer expires
    ROUND_END --> COUNTDOWN : after score ack period
    COUNTDOWN --> WAITING : countdown reaches zero,<br/>reset scores + respawn

    note right of WAITING
        Training: RL agent (is_bot=False)
        satisfies the player requirement
    end note

    note right of ACTIVE
        Training: runner calls step()
        each tick during this phase
    end note
```

---

## 4. Observation Space

The observation is a **structured feature vector** built from `BotWorldView` by `ObservationBuilder`.

| Feature group | Components | Count | Normalization |
|--------------|-----------|-------|---------------|
| **Own state** | x, y, gun_angle | 3 | x,y ÷ arena dims → [0,1]; angle ÷ 2π → [0,1] |
| **Per-opponent** (up to N, zero-padded) | relative_dx, relative_dy, distance, angle_to_target, gun_angle | 5 × N | dx,dy ÷ arena diagonal; distance ÷ diagonal; angles ÷ 2π |
| **Global: tick** | normalized tick | 1 | tick ÷ max_ticks |
| **Global: phase** | one-hot (WAITING, ACTIVE, ROUND_END, COUNTDOWN) | 4 | binary |

**Total observation dimension**: `3 + (max_opponents × 5) + 1 + 4`

For a 6-player lobby (5 opponents): `3 + 25 + 1 + 4 = 33`

```python
class ObservationBuilder:
    def __init__(self, max_opponents: int, arena_width: float, arena_height: float):
        self.max_opponents = max_opponents
        self.arena_width = arena_width
        self.arena_height = arena_height
        self.obs_dim = 3 + (max_opponents * 5) + 1 + 4

    def build(self, view: BotWorldView) -> np.ndarray:
        obs = np.zeros(self.obs_dim, dtype=np.float32)
        # Fill own state, opponent features, global features
        # Zero-pad if fewer opponents than max
        ...
        return obs
```

---

## 5. Action Space

**Continuous**, 3 floats output by the policy network:

| Index | Meaning | Activation | Range | Mapping |
|-------|---------|-----------|-------|---------|
| 0 | `move_x` | tanh | [-1, 1] | `BotControlOutput.move_x` |
| 1 | `move_y` | tanh | [-1, 1] | `BotControlOutput.move_y` |
| 2 | `fire_prob` | sigmoid | [0, 1] | `fire = (fire_prob > 0.5)` |

The policy network outputs a mean vector; during training, actions are sampled from a diagonal Gaussian (for move) with a learned log-std, and a Bernoulli (for fire). During evaluation, we use the mean directly.

---

## 6. Reward Design

Rewards are computed in a separate `rewards.py` module for easy iteration.

| Signal | Value | Rationale |
|--------|-------|-----------|
| Kill (score delta) | +1.0 per kill | Primary objective |
| Death | -0.5 per death | Penalize recklessness |
| Distance shaping (optional) | +0.01 × Δ(closeness to nearest) | Encourage engagement |
| Accuracy bonus (optional) | +0.1 per hit | Encourage aimed fire over spray |

```python
def compute_step_reward(
    prev_score: int,
    curr_score: int,
    prev_deaths: int,
    curr_deaths: int,
) -> float:
    kill_reward = 1.0 * (curr_score - prev_score)
    death_penalty = -0.5 * (curr_deaths - prev_deaths)
    return kill_reward + death_penalty
```

Shaping rewards are toggled via `TrainingConfig` flags and kept small relative to the primary signal.

---

## 7. PPO Agent Architecture

### Network Design

```
Policy Network:
  obs (obs_dim) → Linear(128) → ReLU → Linear(128) → ReLU →
    ├── Linear(2) → tanh  →  move_mean (move_x, move_y)
    ├── Parameter(2)       →  move_log_std (learned)
    └── Linear(1) → sigmoid → fire_prob

Value Network:
  obs (obs_dim) → Linear(128) → ReLU → Linear(128) → ReLU → Linear(1) → value
```

### Hyperparameters

| Parameter | Value | Notes |
|-----------|-------|-------|
| Learning rate | 3e-4 | Adam optimizer |
| Gamma (discount) | 0.99 | Standard for episodic tasks |
| GAE lambda | 0.95 | Generalized Advantage Estimation |
| Clip epsilon | 0.2 | PPO clipping |
| Epochs per update | 4 | Passes over collected rollout |
| Batch size | 64 | Mini-batch for PPO updates |
| Entropy coefficient | 0.01 | Encourage exploration |
| Value loss coefficient | 0.5 | Balance policy vs value loss |

### Model Interface

```python
class PPOAgent:
    def __init__(self, obs_dim: int, lr: float = 3e-4, ...):
        self.policy_net = PolicyNetwork(obs_dim)
        self.value_net = ValueNetwork(obs_dim)
        self.optimizer = torch.optim.Adam(...)

    def select_action(self, obs: np.ndarray) -> np.ndarray:
        """Returns action array [move_x, move_y, fire_prob]."""
        ...

    def store_transition(self, obs, action, reward, done, log_prob, value):
        """Stores experience for end-of-episode learning."""
        ...

    def learn(self) -> dict:
        """Runs PPO update. Returns {'policy_loss', 'value_loss', 'entropy'}."""
        ...

    def save(self, path: str) -> None:
        """Save policy + value nets via torch.save()."""
        ...

    def load(self, path: str) -> None:
        """Load policy + value nets via torch.load()."""
        ...
```

---

## 8. SB3 Migration Path

The headless training runner already exposes `reset() → obs` and `step(action) → (obs, reward, done, info)`. To migrate to Stable Baselines 3:

### Step 1: Create a Gymnasium Env wrapper

```python
import gymnasium as gym
import numpy as np

class ArenaEnv(gym.Env):
    def __init__(self, config: TrainingConfig):
        super().__init__()
        self.runner = TrainingRunner(config)
        self.observation_space = gym.spaces.Box(
            low=-1.0, high=1.0,
            shape=(self.runner.obs_dim,),
            dtype=np.float32,
        )
        self.action_space = gym.spaces.Box(
            low=np.array([-1.0, -1.0, 0.0]),
            high=np.array([1.0, 1.0, 1.0]),
            dtype=np.float32,
        )

    def reset(self, *, seed=None, options=None):
        obs = self.runner.reset()
        return obs, {}

    def step(self, action):
        obs, reward, done, info = self.runner.step(action)
        return obs, reward, done, False, info  # terminated, truncated
```

### Step 2: Replace PPOAgent with SB3

```python
from stable_baselines3 import PPO

env = ArenaEnv(config)
model = PPO("MlpPolicy", env, verbose=1, learning_rate=3e-4)
model.learn(total_timesteps=1_000_000)
model.save("arena_ppo")
```

### What stays the same
- Observation space definition (§4)
- Action space definition (§5)
- Reward function (§6)
- `TrainingRunner` and all production systems
- `RLBotStrategy` for deployment (loads SB3 model instead of raw PyTorch)

### What changes
- `train.py` becomes ~10 lines
- `ppo_agent.py` is no longer needed
- `model_io.py` uses `model.save()`/`PPO.load()` instead of `torch.save`/`torch.load`

---

## 9. File Manifest

### Files to create (all under `game_server/training/`)

| # | File | Purpose |
|---|------|---------|
| 1 | `__init__.py` | Package marker |
| 2 | `config.py` | `TrainingConfig` dataclass — all hyperparameters and paths |
| 3 | `runner.py` | `TrainingRunner` + `TrainingRoomState` — synchronous game loop |
| 4 | `rewards.py` | `compute_step_reward()` — reward computation, easy to iterate |
| 5 | `observation.py` | `ObservationBuilder` — `BotWorldView` → numpy feature vector |
| 6 | `ppo_agent.py` | `PPOAgent` — policy net, value net, `select_action`, `learn` |
| 7 | `rl_strategy.py` | `RLBotStrategy(BotControlStrategy)` — deploy trained model in production |
| 8 | `model_io.py` | `torch.save`/`torch.load` wrappers for checkpointing |
| 9 | `train.py` | Headless training entry point (`python -m training.train`) |
| 10 | `snapshot_adapter.py` | SNAPSHOT dict → `BotWorldView` + `BotControlOutput` → INPUT dict |
| 11 | `ws_client.py` | `GameServerAuth` + `VisualizationClient` — WebSocket client |
| 12 | `visualize.py` | Live visualization entry point (`python -m training.visualize`) |

### Files to modify

| # | File | Change |
|---|------|--------|
| 1 | `game_server/pyproject.toml` | Add `torch`, `numpy`, `httpx`, `websockets` to `[dependency-groups] training`; add `train` and `visualize` poe tasks |

---

## 10. Data Flow

### Headless Training

```
train.py
  │
  ├── PPOAgent.select_action(obs)  →  action (ndarray)
  │
  └── TrainingRunner.step(action)
        ├── Apply action to RL player (accel_x, accel_y, fire_pressed)
        ├── BotSystem.compute_bot_controls()  →  apply to opponent bots
        ├── PlayerSystem.step_players(dt)
        ├── ProjectileSystem.update(dt)
        ├── RoundSystem.step()
        ├── Compute reward (rewards.py)
        ├── Build observation (ObservationBuilder)
        └── Return (obs, reward, done, info)
```

### Live Visualization

```
visualize.py
  │
  ├── GameServerAuth
  │     ├── POST /api/auth/login  →  access_token
  │     └── POST /api/runs        →  {run_id, ws_path, game_token}
  │
  └── VisualizationClient
        ├── WebSocket connect → HELLO → WELCOME
        └── Loop:
              ├── Receive SNAPSHOT
              ├── snapshot_to_world_view(snapshot, player_id)  →  BotWorldView
              ├── RLBotStrategy.decide(view)                   →  BotControlOutput
              ├── control_output_to_input(output, seq)         →  INPUT message
              └── Send INPUT
```

---

## 11. Verification

```bash
# Unit tests for training module
cd game_server && python -m pytest tests/unit/training/ -v

# Smoke test: run 10 episodes headless with random-action stub
cd game_server && python -m training.train --episodes 10 --save-path /tmp/test_model.pt

# Verify model loads and resumes training
cd game_server && python -m training.train --episodes 10 --resume /tmp/test_model.pt --save-path /tmp/test_model_v2.pt

# Smoke test: visualization client connects and runs 1 round
cd game_server && python -m training.visualize --model /tmp/test_model.pt --lobby-id solo --rounds 1

# Existing game server tests still pass
cd game_server && uv run poe validate
```
