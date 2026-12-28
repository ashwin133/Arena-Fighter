# Plan: RL Training Pipeline

> For the implemented trainer, diagrams, recording API and viewer commands, see the [current pipeline guide](../training/README.md). This file preserves the original design plan.

## 1. Context

The strategy pattern refactor is complete:

- `BotControlStrategy` ABC defines the `decide(view: BotWorldView) -> PlayerAction` interface
- `HeuristicBotStrategy` implements the existing difficulty-based bot logic
- `Bot(Player)` subclass holds a strategy reference and `is_bot=True`

The optional `training` group installs the published [rl-sandbox v0.4.0 wheel](https://github.com/ashwin133/rl-sandbox/releases/tag/v0.4.0). Python imports use `rl_sandbox`. Arena Fighter registers the simulation as a Gymnasium environment and uses the library’s REINFORCE trainer and checkpoints.

Run `uv run --locked --group training poe training-tests` from `game_server` to test training, evaluation, checkpoint loading and frozen opponents without Docker.

This plan covers **two modes** of operation:

| Mode | Purpose | Speed | Network |
|------|---------|-------|---------|
| **Headless training** | From `game_server`, run `uv run --group training poe train` | Max speed (env stepped synchronously) | None |
| **Live visualization** | Watch a trained agent play in a real lobby via browser | Real-time (60 Hz server tick) | WebSocket client |

**RL approach**: REINFORCE (vanilla policy gradient) via `rl_sandbox` — no PPO, no custom training loop. Discrete 18-action space matching WASD + space-bar input.

---

### Evaluation settings

From `game_server`, run the following to evaluate every ten training episodes with three games per batch and skip the separate final batch.

```bash
uv run --locked --group training poe train --episodes 100 --eval-interval 10 --eval-episodes 3 --no-final-eval
```

| Option | Default | Behaviour |
| --- | --- | --- |
| `--eval-interval` | 50 | Run periodic evaluation after this many training episodes. Use `none` to disable it. |
| `--eval-episodes` | 5 | Positive number of games per evaluation batch. |
| `--final-eval` / `--no-final-eval` | Enabled | Run or skip a separate final batch, even when training ends on a periodic boundary. |

Use `--eval-interval none --no-final-eval` for training alone. RL Sandbox supplies `options["episode_context"]` at every reset. For example, the default schedule with 50 training episodes produces 60 resets. Both evaluation batches refer to training index 49 and number games from 0 to 4. Only the final batch has `is_final=True`.

### On-demand arena snapshots

Call `ArenaEnv.snapshot()` after reset or any step, including the terminal step. For a wrapped Gymnasium environment, use `env.get_wrapper_attr("snapshot")()`. Each call copies the current tick, elapsed simulation time, phase, players and projectiles. The learning player has `is_you=True`. Player and projectile fields use the same snapshot methods as live matches.

A snapshot contains visual state only. It does not advance the simulation or include enough internal state to resume it. Ordinary resets and steps do not build snapshots.

### Recording selected episodes in memory

From `game_server`, use Python with the optional training group installed. Pass a recorder to the training entry point to inspect complete games after the run.

```python
from training.recording import EpisodeRecorder
from training.train import main

recorder = EpisodeRecorder(record_every=10, record_evaluations=True)
main(["--episodes", "20", "--round-length-seconds", "1"], recorder=recorder)

for episode in recorder.episodes:
    print(episode.context, len(episode.steps), len(episode.frames))
```

This captures training games 10 and 20 plus the five final evaluation games. The recorder uses the zero-based training index from `EpisodeContext` to select every Nth training game. Set `record_every=None` for no training games. `record_evaluations` independently selects both periodic and final evaluation games and defaults to false.

`RecordingWrapper` requires `options["episode_context"]` on reset. It forwards Gymnasium calls and requests snapshots only for selected games. `EpisodeRecorder` owns the active recording. Its `start_episode()`, `record_step()` and `finish_episode()` methods build and store each game.

For each selected game, `frames[0]` is the initial state. Action `steps[i].action` produces `steps[i].reward` and `frames[i + 1]`. The completed episode retains both end flags. An early reset during capture raises an error. Closing the wrapper discards an unfinished game.

Without a recorder, training uses the original environment. Skipped games produce no snapshots. Completed games stay in memory until released by the caller, so choose a sparse interval for long runs.

### Saving and reopening a run

From `game_server`, record every tenth training game and every evaluation game with

```sh
uv run --locked --group training poe train --episodes 20 --record-every 10 --record-evaluations
```

Either flag works independently. Omit both to disable disk recording. Each run gets a unique directory under `<output-dir>/runs/`. The checkpoint remains at `<output-dir>/arenafighter-v0_best.pt`. Choose a distinct output directory to retain checkpoints across runs.

- `manifest.json` stores the run ID, creation time, schema and package versions, resolved simulation and observation settings, algorithm, evaluation schedule and recording choices.
- `episodes/*.npz` holds one compressed archive per selected game. The recorder writes it synchronously at game end and releases the frames. The reader checks the run ID and episode context. Periodic and final batches have distinct filenames even at the same training index.
- `metrics.jsonl` is written when training returns. It contains every training episode, including skipped games, followed by one summary per evaluation batch. Interrupted runs retain completed archives but may lack metrics.

Use the directory printed by the trainer. Listing games reads filenames only. Opening one game requires neither the checkpoint nor earlier games.

```python
from pathlib import Path
from training.persistence import RecordingReader

reader = RecordingReader(Path("models/runs/<run-id>"))
contexts = reader.list_episodes()
game = reader.read_episode(contexts[-1])
print(game.context, len(game.steps), game.frames[-1].tick)
print(reader.manifest.algorithm.gamma, reader.read_metrics()[-1])
```

## 2. Design Decisions

### 2.1 RL agent is a `Player` (not `Bot`)

`RoundSystem.maybe_start_round()` requires at least one non-bot player (`is_bot=False`) to transition from WAITING → ACTIVE. The RL agent is created as `Player(is_bot=False)` so rounds start naturally. Its actions are applied externally by the env's `step()`, not by `BotSystem`.

### 2.2 One synchronous game tick

Both [RoomTicker](../app/room/ticker.py) and [ArenaEnv](../training/arena_env.py) call
[GameSimulation.step](../app/room/simulation.py). The ticker supplies the latest
accepted keyboard inputs under the session lock. Gym supplies a decoded action
for the learner. The simulation collects bot actions, applies all controls,
advances physics and reports whether the round finished.

### 2.3 State and configuration

[GameState](../app/room/state.py) contains players, projectiles, clocks and round
data. Only multiplayer needs a [RoomSession](../app/room/session.py) for locks,
connections, lobby identity and queued inputs. Training uses the same
[SimulationConfig](../app/room/config.py) defaults as the Docker game. Pass a
custom simulation config to `TrainingConfig(simulation=...)` for other arena
sizes or tick rates. The training CLI explicitly selects 30-second rounds.
The [parity test](../tests/unit/training/test_simulation_parity.py) compares
both adapters on every tick of a scripted encounter.

### 2.4 Structured feature observation (not pixels)

The observation is a fixed-size feature vector built from `BotWorldView` — positions, angles, distances, projectile vectors. No screen capture, no CNN. `rl_sandbox` requires `Box` observation space (vector); we satisfy that constraint and keep the policy network small.

### 2.5 Discrete 18-action space (matches WASD + fire)

Human input is WASD + space, which is naturally discrete. The bot interface accepts continuous `(move_x, move_y)` floats but `HeuristicBotStrategy` already normalises to unit length, so a discrete WASD-equivalent action space loses nothing the human can do.

```
action_id ∈ {0..17}
  movement = action_id mod 9   ∈ {idle, N, NE, E, SE, S, SW, W, NW}
  fire     = action_id // 9    ∈ {0, 1}
```

This maps cleanly onto `BaseActionPolicy.choose_action(...) -> int` and onto `gym.spaces.Discrete(18)`.

### 2.6 REINFORCE via `rl_sandbox` — algorithm swap is one-line later

`rl_sandbox` ships REINFORCE today. The policy network is an MLP over a `Box` observation space → `Discrete` actions. If REINFORCE is too high-variance to converge on the arena env, we upgrade `rl_sandbox` to add an actor-critic / PPO algorithm — the env itself does not change. Algorithm choice is owned by `rl_sandbox`, not this repo.

### 2.7 Visualizer is a pure external WebSocket client

The visualization mode connects to a running game server as a normal player — no production code changes needed. It authenticates via HTTP, opens a WebSocket, receives SNAPSHOTs, runs the trained policy, and sends INPUT messages. The browser client sees the agent as another player in the lobby. This is independent of `rl_sandbox`'s built-in matplotlib `EnvViewer` (which is unsuitable for the 2D arena renderer).

---

## 3. Architecture Diagrams

### 3.1 Class Diagram

```mermaid
classDiagram
    direction TB

    class BotControlStrategy {
        <<ABC>>
        +decide(view: BotWorldView) PlayerAction
    }

    class HeuristicBotStrategy {
        -difficulty: str
        +decide(view: BotWorldView) PlayerAction
    }

    class RLBotStrategy {
        -policy: REINFORCEPolicy
        -obs_builder: ObservationBuilder
        -action_mapping: ActionMapping
        +decide(view: BotWorldView) PlayerAction
    }

    BotControlStrategy <|-- HeuristicBotStrategy
    BotControlStrategy <|-- RLBotStrategy

    class TrainingConfig {
        +tick_hz: int
        +dt: float
        +max_ticks_per_episode: int
        +opponent_difficulties: tuple
        +simulation: SimulationConfig
        +max_opponents: int
        +max_projectiles: int
    }

    class GameSimulation {
        +step(actions) StepResult
    }

    class GameState {
        +players: dict
        +projectiles: list
        +clock: RoomClock
        +phase: RoundPhase
    }

    GameSimulation --> GameState

    class ArenaEnv {
        <<gym.Env>>
        +observation_space: Box
        +action_space: Discrete(18)
        -simulation: GameSimulation
        -rl_player_id: str
        -obs_builder: ObservationBuilder
        -action_mapping: ActionMapping
        +reset(seed) tuple[ndarray, dict]
        +step(action: int) tuple[ndarray, float, bool, bool, dict]
    }

    ArenaEnv --> GameSimulation
    ArenaEnv --> ObservationBuilder
    ArenaEnv --> ActionMapping

    class ObservationBuilder {
        -max_opponents: int
        -max_projectiles: int
        -arena_width: float
        -arena_height: float
        +obs_dim: int
        +build(view: BotWorldView) ndarray
    }

    class ActionMapping {
        +N_ACTIONS: int = 18
        +to_control(action_id: int) PlayerAction
    }

    class EnvSpec {
        <<rl_sandbox>>
        +env_id: str
        +physics_tick_s: float
        +solved_reward_threshold: float
        +default_max_steps: int
    }

    class GymEnvApp {
        <<rl_sandbox>>
        +spec: EnvSpec
        +env: gym.Env
        +lock: asyncio.Lock
        +current_obs: ndarray
        +apply_action(policy) StepResult
        +reset_env()
    }

    class REINFORCEPolicy {
        <<rl_sandbox>>
        +choose_action(action_space, observation) int
    }

    GymEnvApp --> ArenaEnv : wraps
    GymEnvApp --> EnvSpec
    REINFORCEPolicy ..|> BaseActionPolicy

    RLBotStrategy --> REINFORCEPolicy
    RLBotStrategy --> ObservationBuilder
    RLBotStrategy --> ActionMapping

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
        +extract_observation_inputs(snapshot, player_id) dict
        +control_output_to_input_message(output, seq) dict
    }

    VisualizationClient --> snapshot_adapter
```

### 3.2 Sequence Diagram: Headless Training Episode

```mermaid
sequenceDiagram
    participant CLI as rl_sandbox train
    participant App as GymEnvApp
    participant Env as ArenaEnv
    participant Pol as REINFORCEPolicy
    participant Sim as GameSimulation
    participant BS as BotSystem
    participant PS as PlayerSystem
    participant PrS as ProjectileSystem
    participant RS as RoundSystem

    CLI->>App: reset_env()
    App->>Env: reset()
    Env-->>App: obs (ndarray)

    loop Each tick until terminated/truncated
        App->>Pol: choose_action(action_space, obs)
        Pol-->>App: action_id (int)

        App->>Env: step(action_id)
        Env->>Env: ActionMapping.to_control(action_id)
        Env->>Sim: step(actions)
        Sim->>BS: compute_bot_controls()
        BS-->>Sim: opponent actions
        Sim->>Sim: apply PlayerAction for each controller
        Sim->>PS: step_players(dt)
        Sim->>PrS: update(dt)
        Sim->>RS: step()
        Sim-->>Env: StepResult
        Env->>Env: compute reward + build observation
        Env-->>App: (obs, reward, terminated, truncated, info)

        App->>App: store transition for episode-end gradient update
    end

    Note over CLI,App: rl_sandbox handles checkpointing,<br/>episode logging, model save
```

### 3.3 Sequence Diagram: Projectile-Aware Self-Play

```mermaid
sequenceDiagram
    participant Trainer as ReinforceTrainer
    participant Env as ArenaEnv
    participant Learner as Learner Policy
    participant BotSystem as BotSystem
    participant Opponent as Frozen RLBotStrategy
    participant Obs as ObservationBuilder
    participant Sim as GameSimulation

    Trainer->>Env: reset()
    Env-->>Trainer: learner_obs

    loop Each training tick
        Trainer->>Learner: sample action(learner_obs)
        Learner-->>Trainer: learner_action
        Trainer->>Env: step(learner_action)

        Env->>Sim: step(actions)
        Sim->>BotSystem: compute_bot_controls(GameState)
        BotSystem->>Opponent: decide(BotWorldView)
        Note over BotSystem,Opponent: BotWorldView includes players plus<br/>projectile x/y/vx/vy snapshots
        Opponent->>Obs: build(projectiles=(x,y,vx,vy), opponents=...)
        Obs-->>Opponent: opponent_obs
        Opponent-->>BotSystem: PlayerAction
        BotSystem-->>Sim: frozen opponent controls

        Sim->>Sim: advance players, projectiles, collisions, round
        Sim-->>Env: StepResult
        Env->>Obs: build learner observation from GameState
        Obs-->>Env: next_learner_obs
        Env-->>Trainer: obs, reward, terminated, truncated, info
    end

    Note over Trainer,Opponent: Only the learner policy is updated.<br/>The opponent checkpoint stays frozen for the run.
```

### 3.4 Sequence Diagram: Live Visualization

```mermaid
sequenceDiagram
    participant V as visualize.py
    participant Auth as GameServerAuth
    participant API as Backend API
    participant WS as Game Server WS
    participant Adapter as snapshot_adapter
    participant Obs as ObservationBuilder
    participant Pol as REINFORCEPolicy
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
        WS-->>V: SNAPSHOT players + projectiles(x,y,vx,vy)
        V->>Adapter: extract_observation_inputs(snapshot, player_id)
        Adapter-->>V: own state, opponents, projectiles, tick, phase
        V->>Obs: build(...)
        Obs-->>V: obs vector
        V->>Pol: choose_action(action_space, obs)
        Pol-->>V: action_id
        V->>Adapter: control_output_to_input_message(output, seq)
        Adapter-->>V: INPUT payload
        V->>WS: INPUT {seq, move, fire}
    end

    Note over Browser,WS: Browser sees the RL agent<br/>as another player in the lobby
```

### 3.5 State Diagram: Round Lifecycle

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
        Training: env.step() advances the
        sim once per tick. Episode ends
        on ROUND_END or after
        max_ticks_per_episode.
    end note
```

---

## 4. Observation Space

The observation is a **structured feature vector** built from `BotWorldView` by `ObservationBuilder`. The `gym.spaces.Box` exposed by `ArenaEnv` declares this shape.

| Feature group | Components | Count | Normalization |
|--------------|-----------|-------|---------------|
| **Own state** | x, y, gun_angle | 3 | x,y ÷ arena dims → [0,1]; angle ÷ 2π → [0,1] |
| **Per-opponent** (up to N, zero-padded) | relative_dx, relative_dy, distance, angle_to_target, gun_angle | 5 × N | dx,dy ÷ arena diagonal; distance ÷ diagonal; angles ÷ 2π |
| **Per-projectile** (up to K=10, zero-padded) | rel_dx, rel_dy, vel_dx, vel_dy, present | 5 × K | dx,dy ÷ arena diagonal; vx,vy ÷ max_projectile_speed; present ∈ {0,1} |
| **Global: tick** | normalized tick | 1 | tick ÷ max_ticks |
| **Global: phase** | one-hot (WAITING, ACTIVE, ROUND_END, COUNTDOWN) | 4 | binary |

**Total observation dimension**: `3 + (max_opponents × 5) + (max_projectiles × 5) + 1 + 4`

For a 6-player lobby (5 opponents, 10 projectile slots): `3 + 25 + 50 + 1 + 4 = 83`

Projectiles are sorted by distance to the agent (nearest first). The velocity features (`vel_dx`, `vel_dy`) tell the agent which direction each projectile is traveling, enabling dodge decisions. The `present` flag distinguishes real projectiles from zero-padded empty slots.

```python
class ObservationBuilder:
    def __init__(self, max_opponents: int, max_projectiles: int,
                 arena_width: float, arena_height: float):
        self.max_opponents = max_opponents
        self.max_projectiles = max_projectiles
        self.arena_width = arena_width
        self.arena_height = arena_height
        self.obs_dim = 3 + (max_opponents * 5) + (max_projectiles * 5) + 1 + 4

    def build(self, view: BotWorldView) -> np.ndarray:
        obs = np.zeros(self.obs_dim, dtype=np.float32)
        # Fill own state, opponent features, projectile features, global features
        # Zero-pad if fewer opponents/projectiles than max
        # Sort projectiles by distance (nearest first)
        ...
        return obs
```

---

## 5. Action Space

**Discrete, 18 actions** = 9 movement states × 2 fire states. Mirrors WASD + space-bar exactly (the same options a human player has).

```
action_id   movement_idx (= action_id mod 9)   fire (= action_id // 9)
0           idle                                False
1..8        N, NE, E, SE, S, SW, W, NW          False
9           idle                                True
10..17      N, NE, E, SE, S, SW, W, NW          True
```

`gym.spaces.Discrete(18)`. `BaseActionPolicy.choose_action(...) -> int` returns the `action_id` directly — no extra wrapping.

### Movement vector table

Coordinates match `client/lib/inputs.js` (positive y is downward, matching canvas coordinates). Diagonals are unit length.

| movement_idx | name  | (move_x, move_y) |
|-------------:|-------|------------------|
| 0            | idle  | (0, 0)           |
| 1            | N     | (0, -1)          |
| 2            | NE    | (0.7071, -0.7071) |
| 3            | E     | (1, 0)           |
| 4            | SE    | (0.7071, 0.7071) |
| 5            | S     | (0, 1)           |
| 6            | SW    | (-0.7071, 0.7071) |
| 7            | W     | (-1, 0)          |
| 8            | NW    | (-0.7071, -0.7071) |

```python
class ActionMapping:
    N_ACTIONS = 18

    _MOVE_VECTORS = (
        (0.0, 0.0),                # idle
        (0.0, -1.0),               # N
        (0.7071068, -0.7071068),   # NE
        (1.0, 0.0),                # E
        (0.7071068, 0.7071068),    # SE
        (0.0, 1.0),                # S
        (-0.7071068, 0.7071068),   # SW
        (-1.0, 0.0),               # W
        (-0.7071068, -0.7071068),  # NW
    )

    @classmethod
    def to_control(cls, action_id: int) -> PlayerAction:
        move_idx = action_id % 9
        fire = bool(action_id // 9)
        move_x, move_y = cls._MOVE_VECTORS[move_idx]
        return PlayerAction(move_x=move_x, move_y=move_y, fire=fire)
```

---

## 6. Reward Design

Rewards are computed in `training/rewards.py` for easy iteration. The live game score is unchanged; reward shaping only applies inside `ArenaEnv`.

| Signal | Value | Rationale |
|--------|-------|-----------|
| Hit / positive score delta | `+1.0 × delta` | Preserve the main objective from game scoring |
| Got hit / negative score delta | `-2.0 × abs(delta)` | Penalize failed dodging more heavily than successful hits |
| Boundary occupancy | `0.0` to `-0.2` per tick | Discourage corner/side camping local minima |

Boundary shaping interpolates linearly from max penalty at an arena side/corner to zero at `15%` of the arena size away from the boundary.

```python
def compute_step_reward(prev_score: int, curr_score: int) -> float:
    delta = curr_score - prev_score
    if delta >= 0:
        return 1.0 * float(delta)
    return -2.0 * float(-delta)
```

Projectile-aware dodging still needs stronger shaping than score deltas alone: a future improvement should reward moving out of predicted collision paths and sort projectile slots by threat/time-to-impact rather than distance.

### Episode boundaries

| Condition | Maps to gym signal |
|-----------|-------------------|
| `RoundPhase` transitions ACTIVE → ROUND_END | `terminated = True` |
| Tick count exceeds `max_ticks_per_episode` | `truncated = True` |
| RL agent is killed (no respawn during round) | `terminated = True` (configurable) |

---

## 7. Algorithm: REINFORCE via `rl_sandbox`

We do not implement the algorithm in this repo. `rl_sandbox` is consumed as a **library** — `game_server` depends on it, not the other way around. We import its building blocks and drive training from `game_server/training/train.py`. **No edits to `rl_sandbox` are required** (confirmed by reading the installed package; see "Public API used" below).

What `rl_sandbox` provides that we use directly:

- MLP `PolicyNetwork` over `Box` obs → `Discrete` actions, hidden size configurable
- `ReinforceTrainer` — episode-end gradient update via discounted returns, Adam, periodic deterministic eval, checkpointing
- `ReinforcePolicy.load(path, expected_env_id)` — re-load checkpoints for deployment with algorithm + env_id validation
- Checkpoint format: `{algorithm, env_id, obs_size, action_size, hidden_size, state_dict}` — load-time validation

### Public API used (verified against installed `rl_sandbox`)

| Import | Purpose |
|--------|---------|
| `rl_sandbox.envs.registry.EnvSpec` | Pydantic model: `env_id`, `physics_tick_s`, `solved_reward_threshold`, `rolling_window=100`, `default_max_steps=500` |
| `rl_sandbox.models.training.TrainingConfig` | Pydantic model: `num_episodes`, `gamma=0.99`, `learning_rate=1e-3`, `hidden_size=128` |
| `rl_sandbox.training.reinforce.ReinforceTrainer` | `ReinforceTrainer(env, config, spec)` → `.train() -> TrainingResult`, `.save_model(path)`, `.load_model(path)` |
| `rl_sandbox.policy.reinforce.ReinforcePolicy` | `.load(path, expected_env_id) -> ReinforcePolicy`; `.choose_action(action_space, obs) -> int` |
| `rl_sandbox.policy.base.BaseActionPolicy` | ABC (only needed if we want custom policies) |

Confirmed: `ReinforceTrainer` does **not** consult `SUPPORTED_ENVS`. It only uses `self._env.reset()` / `self._env.step()` and `spec.rolling_window` / `spec.solved_reward_threshold`. So we build our own `EnvSpec("ArenaFighter-v0", ...)` in-repo and pass it directly.

Not used: `GymEnvApp` (wraps `gym.Env` for the live matplotlib viewer; our training loop runs the env directly via the trainer, and our live visualization uses a real WebSocket client, not the viewer).

### Wiring it together

```python
# game_server/training/train.py
import gymnasium as gym

from rl_sandbox.envs.registry import EnvSpec
from rl_sandbox.models.training import TrainingConfig
from rl_sandbox.training.reinforce import ReinforceTrainer

import game_server.training  # side-effect: gym.register("ArenaFighter-v0", ...)

spec = EnvSpec(
    env_id="ArenaFighter-v0",
    physics_tick_s=1.0 / 60.0,
    solved_reward_threshold=10.0,   # tune after baseline runs
    rolling_window=100,
    default_max_steps=3600,         # 60s at 60 Hz
)
config = TrainingConfig(
    num_episodes=5000,
    gamma=0.99,
    learning_rate=5e-4,
    hidden_size=128,
)
env = gym.make(spec.env_id)
trainer = ReinforceTrainer(env=env, config=config, spec=spec)
result = trainer.train()
trainer.save_model(Path("./models/arenafighter-v0_best.pt"))
```

And for deployment:

```python
# game_server/training/rl_strategy.py
from rl_sandbox.policy.reinforce import ReinforcePolicy

class RLBotStrategy(BotControlStrategy):
    def __init__(self, model_path: Path, obs_builder: ObservationBuilder):
        self._policy = ReinforcePolicy.load(model_path, expected_env_id="ArenaFighter-v0")
        self._obs_builder = obs_builder

    def decide(self, view: BotWorldView) -> PlayerAction:
        obs = self._obs_builder.build(view)
        action_id = self._policy.choose_action(action_space=ARENA_ACTION_SPACE, observation=obs)
        return ActionMapping.to_control(action_id)
```

### Gymnasium quirk to handle

`gym.make()` will pass `render_mode=None` to our env constructor. `ArenaEnv.__init__` should accept (and ignore) `render_mode` to stay Gymnasium-compliant — even though we never render via matplotlib.

### Suggested hyperparameters (starting point)

| Parameter | Value | Notes |
|-----------|-------|-------|
| `hidden_size` | 128 | `TrainingConfig.hidden_size` |
| `learning_rate` | 5e-4 | `TrainingConfig.learning_rate` |
| `num_episodes` | 5000+ | Arena is harder than CartPole; expect long runs |
| `gamma` | 0.99 | `TrainingConfig.gamma` |
| `rolling_window` | 100 | `EnvSpec.rolling_window` — for "solved" check |

### If REINFORCE proves too high-variance

The fallback is to add an actor-critic / PPO algorithm to `rl_sandbox` (separate work item, separate repo). The arena env, observation, action mapping, and reward function defined here remain unchanged.

---

## 8. Algorithm Swap Path

The arena env is decoupled from the algorithm via the `gym.Env` boundary. To swap REINFORCE for another algorithm:

1. **Same framework, new algorithm**: extend `rl_sandbox` with a new `BaseActionPolicy` subclass and a corresponding training entry point. No changes here.
2. **Different framework (e.g. SB3)**: import `ArenaEnv` directly and pass it to `stable_baselines3.PPO("MlpPolicy", env, ...)`. `ArenaEnv` is already a vanilla `gym.Env`.

What stays the same regardless of algorithm:
- Observation space (§4)
- Action space (§5)
- Reward function (§6)
- `ArenaEnv`, `GameState`, and all production systems
- `RLBotStrategy` for deployment (loads whatever checkpoint format the chosen algorithm produces)

---

## 9. File Manifest

### Files to create (under `game_server/training/`)

| # | File | Purpose |
|---|------|---------|
| 1 | `__init__.py` | Package marker; calls `gym.register("ArenaFighter-v0", entry_point="game_server.training.arena_env:ArenaEnv")` |
| 2 | `config.py` | `TrainingConfig` dataclass — arena dims, opponent count, episode length, etc. |
| 3 | `app/room/state.py` | Shared synchronous `GameState` |
| 4 | `arena_env.py` | `ArenaEnv(gym.Env)` — synchronous tick loop in `step()` |
| 5 | `observation.py` | `ObservationBuilder` — `BotWorldView` → numpy feature vector |
| 6 | `action_mapping.py` | `ActionMapping` — `int` → `PlayerAction` |
| 7 | `rewards.py` | `compute_step_reward()` — reward computation, easy to iterate |
| 8 | `train.py` | Training entry point — instantiates `GymEnvApp` + `REINFORCEPolicy` from `rl_sandbox`, runs the loop, saves checkpoint (`python -m game_server.training.train`) |
| 9 | `rl_strategy.py` | `RLBotStrategy(BotControlStrategy)` — load checkpoint, run inference for live deployment |
| 10 | `snapshot_adapter.py` | SNAPSHOT dict → `BotWorldView` + `PlayerAction` → INPUT dict |
| 11 | `ws_client.py` | `GameServerAuth` + `VisualizationClient` — WebSocket client |
| 12 | `visualize.py` | Live visualization entry point (`python -m game_server.training.visualize`) |

### Files to modify

| # | File | Change |
|---|------|--------|
| 1 | `game_server/pyproject.toml` | The optional `training` group includes `rl-sandbox`, `numpy`, `httpx`, `websockets` and `gymnasium`. The Poe tasks are `train` and `visualize`. |

### `rl_sandbox` changes

None. Verified against the installed package — `ReinforceTrainer` accepts any `gym.Env` + custom `EnvSpec` and does not consult `SUPPORTED_ENVS`. The full set of imports used is listed in §7.

---

## 10. Data Flow

### Headless Training (driven by `python -m game_server.training.train`)

```
game_server/training/train.py            (uses rl_sandbox as a library)
  │
  ├── import game_server.training        # registers ArenaFighter-v0
  ├── env = gym.make("ArenaFighter-v0")
  ├── app = GymEnvApp(spec=EnvSpec("ArenaFighter-v0", ...), env=env)
  ├── policy = REINFORCEPolicy(obs_dim, n_actions=18, hidden_size=128)
  │
  ├── REINFORCEPolicy.choose_action(action_space, obs)  →  action_id (int)
  │
  └── ArenaEnv.step(action_id)
        ├── ActionMapping.to_control(action_id)         →  PlayerAction
        ├── GameSimulation.step(actions)                →  StepResult
        ├── compute_step_reward(...)
        ├── ObservationBuilder.build(...)               →  obs (ndarray)
        └── return (obs, reward, terminated, truncated, info)
```

### Live Visualization

```
python -m game_server.training.visualize --model ./models/arenafighter-v0_best.pt --lobby-id solo
  │
  ├── GameServerAuth
  │     ├── POST /api/auth/login  →  access_token
  │     └── POST /api/runs        →  {run_id, ws_path, game_token}
  │
  └── VisualizationClient
        ├── WebSocket connect → HELLO → WELCOME
        └── Loop:
              ├── Receive SNAPSHOT with projectile x/y/vx/vy
              ├── extract_observation_inputs(snapshot, player_id)
              ├── ObservationBuilder.build(...)                →  obs
              ├── REINFORCEPolicy.choose_action(...)           →  action_id
              ├── ActionMapping.to_control(action_id)          →  PlayerAction
              ├── control_output_to_input_message(output, seq) →  INPUT message
              └── Send INPUT
```

---

## 11. Verification

```bash
# Unit tests for the training module
cd game_server && python -m pytest tests/unit/training/ -v

# Smoke test: env constructs and runs a few random-action steps
cd game_server && python -c "
import gymnasium as gym
import game_server.training  # registers ArenaFighter-v0
env = gym.make('ArenaFighter-v0')
obs, _ = env.reset()
for _ in range(100):
    obs, r, term, trunc, _ = env.step(env.action_space.sample())
    if term or trunc: obs, _ = env.reset()
print('OK')
"

# Quick training run (in-repo entry point, uses rl_sandbox as a library)
cd game_server && python -m game_server.training.train --episodes 50

# Live visualization in the browser-facing game server
docker compose up --build  # in another terminal
cd game_server && python -m game_server.training.visualize \
    --model ./models/arenafighter-v0_best.pt \
    --lobby-id solo \
    --rounds 1

# Existing game server tests still pass
cd game_server && uv run poe validate
```
