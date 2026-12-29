# Arena Fighter reinforcement learning

See [Reinforcement Learning Curriculum](reinforcement-learning-curriculum.md) for the activities, their parameters and runnable examples.

The [RL experiment log](experiments/README.md) tracks checkpoints, evaluation results and replays.

## 1. The whole pipeline

One training run produces a policy checkpoint. Optional recordings preserve what happened during learning, including the decisions of earlier versions of the policy.

```mermaid
flowchart TD
    CLI["training.train CLI"] --> Trainer["ArenaReinforceTrainer"]
    Trainer -->|observation| Policy["Policy network"]
    Policy -->|action ID| Env["ArenaEnv or DodgeEnv"]
    Env -->|controls| Game["GameSimulation · players, bots, projectiles, rounds"]
    Game -->|state and scores| Env
    Env -->|next observation, reward, end flags| Trainer
    Trainer -->|update after each training batch| Policy
    Trainer -->|save weights| Model[("Checkpoint .pt")]
    Model --> Bot["RLBotStrategy or WebSocket player"]
    Env -.->|selected frames| Capture["RecordingWrapper"]
    Policy -.->|optional original decision| Capture
    Capture --> Files[("Run directory")]
    Trainer -->|metrics at completion| Files
    Files --> API["Local viewer API"]
    API --> UI["Replay · Live · Run metrics"]
    UI --> Canvas["ArenaCanvas"]
```

The game runs synchronously inside Python. A training tick advances simulated time by a fixed amount regardless of wall-clock speed. Neither the multiplayer service nor a browser is needed to train.

## 2. Who owns what

```mermaid
classDiagram
    class ArenaReinforceTrainer {
        train()
        _collect_episode()
        _update_batch()
    }
    class ReinforceTrainer {
        _evaluate()
        compute_returns()
        save_model()
    }
    class ReinforcePolicy {
        sample_for_training()
        choose_greedy_action()
        choose_action()
    }
    class BaseArenaEnv {
        reset()
        _advance()
        snapshot()
    }
    class ArenaEnv {
        step()
        _match_reward()
    }
    class DodgeEnv {
        step()
        _spawn_if_due()
        _tick()
    }
    BaseArenaEnv <|-- ArenaEnv
    BaseArenaEnv <|-- DodgeEnv
    DodgeEnv *-- ProjectileSpawner : when to launch
    DodgeEnv *-- ProjectileGuidance : how to steer
    DodgeEnv *-- "0..*" RewardFunction : tick rewards
    class RecordingWrapper {
        reset()
        step()
        close()
    }
    class GameSimulation {
        prepare_round()
        step()
    }
    ReinforceTrainer <|-- ArenaReinforceTrainer
    ReinforcePolicy <|-- ArenaPolicy
    ArenaReinforceTrainer *-- ArenaPolicy
    ReinforcePolicy --> PolicyNetwork
    ArenaReinforceTrainer --> BaseArenaEnv : default
    ArenaReinforceTrainer --> RecordingWrapper : opt in
    RecordingWrapper --> BaseArenaEnv : delegates
    BaseArenaEnv *-- GameSimulation
    BaseArenaEnv --> ObservationBuilder
    GameSimulation *-- BotSystem
    BotSystem --> BotControlStrategy
    BotControlStrategy <|-- RLBotStrategy
    BotControlStrategy <|-- HeuristicBotStrategy
    RLBotStrategy --> ReinforcePolicy
    RecordingWrapper --> EpisodeRecorder
    EpisodeRecorder --> RecordingWriter : completed game
    RecordingWrapper --> LivePublisher
    ReinforcePolicy ..> DecisionBuffer : on_decision
    RecordingWrapper --> DecisionBuffer : consumes matching action
```

| Read this file | Question it answers |
|---|---|
| [train.py](train.py) | Which settings create the arena, trainer, recording wrapper and checkpoint? |
| [reinforce.py](reinforce.py) | How are games collected, returns normalized and movement exploration rewarded? |
| [base_arena_env.py](base_arena_env.py) | How do reset, simulation ticks, observations and snapshots work? |
| [arena_env.py](arena_env.py), [tasks.py](tasks.py) | How do combat and escape rewards differ? |
| [dodge/presets.py](dodge/presets.py) | Which settings define each activity? |
| [dodge/env.py](dodge/env.py) | How does one action advance the drill? |
| [spawning](dodge/spawning.py), [guidance](dodge/guidance.py), [rewards](dodge/rewards.py) | When do shots launch, how do they turn and what does the agent earn? |
| [simulation.py](../app/room/simulation.py) | In what order do bots, movement, collisions and round transitions run? |
| [observation.py](observation.py), [action_mapping.py](action_mapping.py), [rewards.py](rewards.py) | What can the learner see, do and optimize? |
| [recording.py](recording.py), [diagnostics.py](diagnostics.py), [live.py](live.py) | Which decisions and frames are captured? |
| [episode_file.py](episode_file.py), [persistence.py](persistence.py), [viewer_api.py](viewer_api.py) | How does a browser recover a single game? |
| [Viewer.tsx](../../client/src/viewer/Viewer.tsx), [Replay.ts](../../client/src/viewer/Replay.ts) | How does playback select a run and control the game clock? |

[ArenaReinforceTrainer](reinforce.py) owns the training loop, evaluation schedule and batch update. It inherits greedy evaluation, discounted returns, normalization, policy loss and checkpoint handling from RL Sandbox v0.5.0. ArenaPolicy adds movement entropy when enabled.

## 3. From CLI to checkpoint

```mermaid
sequenceDiagram
    actor Dev as Developer
    participant CLI as train.main
    participant T as ArenaReinforceTrainer
    participant E as Gym environment
    participant P as ArenaPolicy
    participant A as Adam
    participant D as Disk
    Dev->>CLI: Set training, evaluation and recording options
    CLI->>E: gym.make, optionally wrap
    CLI->>T: Construct with env, algorithm config and EnvSpec
    opt Warm start
        CLI->>T: load_model(path)
    end
    CLI->>T: train(eval_interval, eval_episodes, final_eval)
    loop Each training index i
        T->>E: reset with training context i
        E-->>T: Initial observation
        loop Until terminated or truncated
            alt Movement bonus enabled
                T->>P: sample_with_entropy(observation)
            else Default
                T->>P: sample_for_training(observation)
            end
            P-->>T: Action, differentiable log probability, entropy
            T->>E: step(action)
            E-->>T: Observation, reward, terminated, truncated, info
        end
        T->>T: Add completed game to training batch
        opt Batch full or last training game
            T->>T: Discount each game and normalize across the batch
            T->>T: Average game losses including optional movement bonus
            T->>A: Update weights once and clear batch
        end
        opt Periodic boundary
            T->>E: Evaluation resets at i, greedy games, no update
        end
    end
    opt Final evaluation enabled
        T->>E: Separate final batch at the last i
    end
    T-->>CLI: TrainingResult
    opt Run directory enabled
        CLI->>D: Write metrics.jsonl
    end
    CLI->>D: Save final weights and network dimensions
```

The CLI selects `ArenaFighter-v0` for matches and corner escape and a [preset](dodge/presets.py) for each dodge drill. Matches have a safety cap of `int((seconds + 1) * tick_hz)` steps. Escape also caps play at the task limit. Dodge ends at the first hit or the survival horizon. Defaults are 1,000 games, one easy opponent, 30 seconds, 60 Hz, learning rate 0.0005, discount 0.99 and two 128-unit hidden layers. The trainer infers the input and action dimensions from the Gymnasium spaces.

Each reset carries an `EpisodeContext` in `options["episode_context"]`. The trainer owns scheduling. The wrapper reads the identity once per reset. For a four-game run with interval 2, one evaluation per batch, final evaluation enabled and capture every second game, the last three recordings are distinct.

| Display | Training index | Mode | Evaluation index | Final |
|---|---:|---|---:|---|
| Episode 4 | 3 | training | — | false |
| Eval 4 · 1 | 3 | evaluation | 0 | false |
| Final 4 · 1 | 3 | evaluation | 0 | true |

Periodic evaluation defaults to every 50 games with five games per batch. Use `--eval-interval none` and `--no-final-eval` independently. Evaluation uses the largest joint action probability and frozen weights. The training schedule and recording schedule are independent.

## 4. One decision and one game tick

```mermaid
sequenceDiagram
    participant T as Trainer
    participant P as ArenaPolicy
    participant D as DecisionBuffer
    participant W as RecordingWrapper
    participant E as ArenaEnv or DodgeEnv
    participant G as GameSimulation
    participant B as BotSystem
    participant O as ObservationBuilder
    T->>P: Observation at tick t
    P->>P: Compute 18 probabilities and select action
    opt Diagnostics enabled
        P->>D: on_decision with observation, probabilities and action
    end
    P-->>T: Selected action
    T->>W: step(selected action)
    opt Diagnostics enabled
        W->>D: Take and verify the selected action
    end
    W->>E: step(action)
    E->>G: Movement plus fire in combat, movement only in dodge
    G->>B: Request controls for bots
    B-->>G: One action per strategy
    G->>G: Apply controls, advance players and projectiles, resolve scores and round
    G-->>E: StepResult
    E->>E: Evaluate reward and episode end
    opt Dodge launch due and still active
        E->>E: Sample spawn and aim once at current position
    end
    E->>O: Build next observation
    E-->>W: Observation, reward and end flags
    opt Recorded game or live sample due
        W->>E: snapshot at tick t + 1
        W->>W: Pair decision and reward with resulting frame
    end
    W-->>T: Unchanged Gymnasium result
```

### Custom environments

`BaseArenaEnv.reset()` creates fresh state, prepares the round, applies any layout and calls the environment's `_setup_episode()` before returning the initial observation. Both subclasses call `_advance(control)` once per physics tick. That runs the same synchronous movement, projectile, collision and round logic as multiplayer. The shared snapshot method captures the resulting state for the viewer.

- `ArenaEnv.step()` applies movement and fire. It uses match scoring or delegates to `EscapeCorner`.
- `DodgeEnv.step()` holds one movement command for up to `action_repeat` ticks. Each tick runs guidance, physics, termination checks, spawning and rewards. A hit takes precedence over survival.

### Dodge presets

Start with `dodge_practice()`, `homing_practice()` or `pursuit_practice()`. See the [curriculum](reinforcement-learning-curriculum.md) for defaults and CLI examples. To try a different combination, pass the parts directly.

```python
from training.dodge import DodgeEnv, SingleSpawner, HomingGuidance, SurvivalReward

env = DodgeEnv(
    spawner=SingleSpawner(speed=400),
    guidance=HomingGuidance(max_turn_rate=0.5),
    rewards=[SurvivalReward()],
    action_repeat=6,
)
```

```mermaid
sequenceDiagram
    participant T as Trainer
    participant E as DodgeEnv
    participant G as GameSimulation
    participant R as Recorder
    T->>E: reset with episode context
    E->>G: Prepare agent without bots
    E->>E: Launch first shot and initialise reward state
    E-->>T: Initial observation
    T->>E: step(action)
    loop Until repeat limit, hit or horizon
        E->>E: Steer active shots
        E->>G: Advance movement and projectiles one tick
        G-->>E: Updated state
        E->>E: Check outcome, spawn if active and due
        E->>E: Sum tick rewards
        opt Recording or live preview
            E->>R: Tick reward and outcome
        end
    end
    E-->>T: Observation, discounted reward, end flags and info
```

Shots launch from a valid point on a circle around the agent. Initial aim adds Gaussian noise in degrees. Straight shots retain their heading between bounces. Homing updates the heading before each active tick. A seeded reset and the same actions reproduce a trajectory.

For a six-tick decision, the environment returns `r0 + γ r1 + … + γ⁵ r5`. The trainer uses `γ⁶` between decisions. The final decision stops at the last actual tick. Inspect `info["ticks_elapsed"]` and `info["reward_components"]` for the duration and discounted contributions. Replay stores each tick's raw reward and the decision held on that tick. The viewer uses the per-tick discount from `arena.dodge.gamma`.

All activities use the combat checkpoint ID `ArenaFighter-v0`. The Gymnasium ID selects the implementation. The checkpoint ID identifies the common policy format. Keep `--max-opponents` and `--hidden-size` constant for transfer. Dodge reserves empty opponent slots and stores its launch, guidance, repeat and reward settings in `manifest.json` under `arena.dodge`. The viewer shows the sampled fire command even though Dodge ignores it.

### Starting layouts and tasks

A **scenario** sets the initial positions and gun angles once, after bots spawn and before the first observation and recording. A **task** sets the reward and episode end conditions. Both use the same physics and bot strategies as a match.

From `game_server`, run a corner drill and save the games for replay.

```sh
uv run --group training python -m training.train --scenario corner --task escape-corner \
  --episodes 20 --record-every 1 --record-evaluations --output-dir models/corner
```

Omit `--task` to play a normal match from the same layout. Use `--scenario path/to/layout.json` for custom coordinates in arena units and angles in radians.

```json
{
  "name": "crossfire",
  "agent": {"x": 50, "y": 50},
  "opponents": [{"x": 300, "y": 50, "gun_angle": 3.14}, {"x": 50, "y": 300}]
}
```

The CLI infers the bot count from the layout. Set `--max-opponents` to a larger checkpoint's capacity to keep the same observation shape. Extra slots stay empty. With an explicit Python training config, supply one opponent difficulty per bot.

```python
from training.arena_env import ArenaEnv
from training.scenario import ArenaScenario, Spawn, corner_spawn
from training.tasks import EscapeCorner

env = ArenaEnv(scenario=corner_spawn(), task=EscapeCorner(distance=500, max_ticks=300))
obs, info = env.reset()
alternate = ArenaScenario(
    name="closer", agent=Spawn(x=80, y=80), opponents=corner_spawn().opponents
)
obs, info = env.reset(options={"scenario": alternate})  # This episode only
```

Escape requires reaching a radius of 500 units from the top-left corner before taking a hit. Each step earns the change in radial distance divided by the target radius. Escape adds +1. A hit ends the drill with −1 for that tick, even on a simultaneous crossing. The 300-tick limit truncates the drill after five seconds at 60 Hz. Shorter game limits still apply. The final step reports `info["task_outcome"]` as `escaped`, `hit`, `timeout` or `round_end`.

### Observation and action

The observation is a float32 vector of length `3 + 5N + 5K + 5`. With one opponent and ten projectile slots it contains 63 numbers. Unused slots are zero.

| Group | Features |
|---|---|
| Self | Normalized x, y and gun angle |
| Each of N opponents | Relative x and y, distance, direction to target and gun angle |
| Each of K nearest projectiles | Relative x and y, velocity x and y, presence |
| Global | Fraction of tick budget used and four phase indicators |

The network applies two linear layers with ReLU, then a linear output and softmax. The first nine actions hold fire. The next nine request fire. In each group the order is idle, north, northeast, east, southeast, south, southwest, west, northwest. A fire command can be blocked by cooldown.

For example, action 14 requests south and fire. If action 5 has probability 0.15 and action 14 has 0.30, south has probability 0.45. Given south, firing has probability `0.30 / 0.45 = 66.7%`. Unconditional firing sums actions 9 through 17. Pin any direction to inspect its conditional probability. An impossible direction has no conditional distribution.

### Reward, returns and optimization

Escape and dodge replace steps 1 and 2 with their own rewards. The dodge survival component awards +0.01 per safe tick and +1 on completion. A hit replaces that tick’s reward with −1 and takes precedence on the final tick.

1. Take the net change in agent score for the tick. Positive changes earn one per point, negative changes cost two per point. A protected target gives neither side a score change.
2. Add a boundary penalty. With defaults it scales linearly from zero at 15% of the shorter arena dimension from the nearest wall to −0.2 at the wall. This can still change reward on a tick with no score change.
3. Work backwards with `G[t] = reward[t] + gamma * G[t+1]` and a terminal value of zero. For rewards `[1, 0, -2]` and gamma 0.5 the returns are `[0.5, -1, -2]`.
4. Combine the games' returns and normalize across all decisions in the batch. Subtract the mean and divide by the sample standard deviation plus 1e-8. A single return stays unchanged.
5. For each game, sum `-log(probability of chosen action) × normalized return` and subtract any movement entropy bonus. Average the game losses, backpropagate and call Adam once.

### Training batches

`--episodes-per-batch` defaults to 1. With 17 games and a batch size of 8, the trainer updates after games 8, 16 and 17. It retains the computation graphs until each update, so larger batches use more memory.

Discounting restarts at every episode boundary. With γ = 0.5, rewards `[1, 2]` and `[5]` produce returns `[2, 2]` and `[5]`. Normalizing the three values together preserves the difference between the two games. Each game still gets its own loss and reward in the viewer.

Periodic evaluation uses the latest completed update, even partway through a batch. Evaluation games never enter training batches. Final evaluation runs after the last update. `--eval-episodes` controls how many greedy games to play at each evaluation.

### Movement exploration

Run from `game_server` with the training dependencies installed.

```bash
uv run --locked --group training python -m training.train --task pursuit --episodes 500 \
  --episodes-per-batch 8 --movement-entropy-weight 0.05 --record-every 100
```

The default weight of zero disables the bonus. A positive weight encourages the policy to try different moves. For each of the nine movement choices (including idle), add the probabilities of firing and holding fire. A policy that always moves north gets zero movement entropy even if it fires half the time.

```python
loss = policy_loss - movement_entropy_weight * sum(movement_entropies)
```

Both terms sum over the training decisions in one episode. The bonus changes the gradient, leaving rewards and greedy evaluation unchanged. The run manifest stores `movement_entropy_weight` and `episodes_per_batch`. The viewer's entropy metric still covers all 18 joint actions. Existing checkpoints work without a new loader.

The viewer at frame 1 shows the first action's reward, the cumulative reward through that action and the **remaining** return from state 1. With the example above those values are 1, 1 and −1. The probabilities and observation describe the decision at state 0. Frame 0 has no preceding decision.

## 5. Recording, replay and live viewing

```mermaid
sequenceDiagram
    participant W as RecordingWrapper
    participant R as EpisodeRecorder
    participant F as Run directory
    participant A as Viewer API
    participant U as Viewer
    participant C as ArenaCanvas
    opt Selected game
        W->>R: Initial frame and every transition
        R->>F: Atomically publish one compressed archive at game end
    end
    U->>A: Request run index and one episode key
    A->>F: RecordingReader opens that archive
    F-->>U: Frames and steps via API
    U->>C: Replay supplies frame and simulation time
    opt Live preview enabled
        loop While watching
            U->>A: Request newest frame
            A->>F: Renew watch and read last published frame
            W->>F: Replace live.json when due and watched
            A-->>U: Latest sample or no fresh frame
            U->>C: Draw sampled state
        end
    end
```

A run lives under `<output-dir>/runs/<run-id>/`. The API only needs that directory tree. Serve trusted local files and keep both servers on loopback.

| File | When it appears | Contents |
|---|---|---|
| `manifest.json` | Before training | Identity, versions, simulation, hyperparameters, evaluation and capture settings |
| `episodes/*.npz` | After each selected game | N actions and rewards, N + 1 visual states, identity and both end flags. Optional float32 observation and probability columns |
| `metrics.jsonl` | After training returns | Every training episode followed by periodic and final batch summaries |
| `watch`, `live.json` | While using live preview | Last viewer request and one replaceable sample. These can remain after the run |

The API at `http://127.0.0.1:8011/docs` lists the routes. `GET /viewer/runs` discovers runs. Append `/{run_id}` for a manifest and episode keys, then `/episodes/{key}`, `/metrics` or `/live` for individual resources. A missing metrics file can indicate an active or interrupted run. Completed archives remain readable.

**Replay** uses [Replay](../../client/src/viewer/Replay.ts) as a [FrameSource](../../client/src/game/FrameSource.ts). Playback time controls interpolation, hit effects and trails. The playhead can move backwards without rerunning physics. Use the arrow keys for one tick, Shift with arrows for one second, or the event buttons for nonzero rewards. The speed selector changes playback only.

**Follow latest recording** periodically lists completed files and selects the newest matching game. It can skip intervening games as training advances. All selected archives remain available.

**Live preview** requests one current frame at a time. With `--live`, the trainer checks for a recent viewer request at most 15 times per second before constructing an extra snapshot. The API renews the watch for two seconds. A slow tab misses frames and never builds a queue. The trainer performs bounded local file writes synchronously and never waits for a browser response. A sampled frame can belong to an entirely different game from the previous sample. Use replay for exact stepping.

**Run metrics** shows reward, loss and entropy per training episode plus evaluation means in batch order. Compare two training episodes even if neither was recorded. Evaluation rows distinguish periodic and final batches and show their mean, standard deviation and sample count.

**Diagnostics** enables RL Sandbox’s public `trainer.train(on_decision=decisions.capture)` callback. The policy sends independent NumPy copies of the original observation and 18 probabilities with the chosen action before each training or evaluation step. [DecisionBuffer](diagnostics.py) holds one decision. The wrapper checks its action and consumes it on every step, including skipped games. It converts only recorded or published decisions to the existing archive format. Omit `--diagnostics` to avoid the callback and its copies. Older recordings without diagnostics still show unavailable data.

## 6. From checkpoint to a playing bot

```mermaid
sequenceDiagram
    participant M as Checkpoint
    participant B as RLBotStrategy
    participant O as ObservationBuilder
    participant P as ArenaPolicy
    participant G as GameSimulation
    B->>P: load(path, expected_env_id)
    P->>M: Read architecture and weights
    loop Each active tick
        G->>B: BotSystem requests decide(world view)
        B->>O: Build features relative to this bot
        O-->>B: Observation
        B->>P: choose_action without gradients
        P-->>B: Sampled action ID
        B-->>G: Decoded PlayerAction
    end
```

The CLI saves the last weights in `arenafighter-v0_best.pt`. The historical filename does not imply a search for the best evaluation score. The checkpoint includes the algorithm, environment ID, observation size, action count and hidden size. It excludes Adam state. Warm starting loads weights into a new training run. Use a different output directory to keep earlier checkpoints.

- `--init-model` initializes the learner. Match the observation and hidden dimensions.
- `--opponent-model` loads a fixed [RLBotStrategy](rl_strategy.py) for opponents. Without it they use heuristic strategies.
- [visualize.py](visualize.py) logs into a multiplayer lobby and runs a [VisualizationClient](ws_client.py) over WebSocket. It builds features from live snapshots and submits actions. Match the original observation settings, especially opponent count. Both bot paths sample actions. Scheduled evaluations take the largest probability.

## 7. Try it locally

Use Python 3.12 with uv and a supported Node version with npm. Start each terminal at the repository root. Docker is unnecessary for the training viewer.

**Terminal 1** serves recordings.

```sh
cd game_server
uv run --locked --group training python -m training.viewer_api
```

**Terminal 2** starts the development client.

```sh
cd client
npm ci
npm run dev -- --host 127.0.0.1
```

**Terminal 3** starts a run.

```sh
cd game_server
uv run --locked --group training poe train --episodes 500 --max-opponents 3 \
  --record-every 25 --record-evaluations --live --diagnostics
```

Open [the viewer](http://127.0.0.1:5173/viewer.html), refresh the run list and select **Live preview** while training. Then choose **Replay**, step forward once and pin a movement direction. Select **Run metrics** after training finishes. For a custom `--output-dir`, point the API at its `runs` subdirectory with `--runs`.

Omit all recording and live flags for the ordinary training path. No wrapper, decision callback or viewer I/O is added. Use `--diagnostics` only with a capture option. For a small saved example, try `--episodes 4 --record-every 1 --round-length-seconds 3 --diagnostics`.

### Verify the pipeline

From `game_server`, run `uv run --locked --group training poe training-tests`. From `client`, run `npm run test:unit`, `npx playwright install chromium` and `npx playwright test --config viewer.config.ts`. The browser tests generate their own temporary run and use ports 8012 and 5197.

These historical measurements used RL Sandbox 0.4 before the callback migration. Each row used a fresh process, a warm-up game, one CPU thread, 30 ten-second games, one easy bot and no evaluations. Tick rates use nominal simulated duration. Peak resident memory includes the Python and PyTorch runtime. The slow reader checked the newest file twice per second. Small timing differences are noise.

| Capture | Approx. ticks/s | Peak MiB | Average bytes per saved game | Mean archive write |
|---|---:|---:|---:|---:|
| Off | 7,739 | 245 | — | — |
| Every fifth | 7,650 | 254 | 72,363 | 4.6 ms |
| Every game | 6,546 | 254 | 78,158 | 4.7 ms |
| Live only, slow reader | 7,880 | 247 | — | — |
| Every game with diagnostics | 6,161 | 257 | 160,005 | 7.7 ms |
