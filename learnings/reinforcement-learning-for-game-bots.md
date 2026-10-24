# Reinforcement Learning for Game Bots

Topic: training game bots using reinforcement learning (RL), from first principles to production deployment.

## Part 1: Reinforcement Learning Fundamentals

### What is RL?

RL is a type of machine learning where an **agent** learns by interacting with an **environment**. Unlike supervised learning (where you provide correct answers), in RL the agent discovers good behavior through trial and error, guided by a **reward signal**.

The core loop:
1. Agent observes the current **state** of the environment.
2. Agent chooses an **action** based on its **policy** (a function from states to actions).
3. Environment advances to a new state and returns a **reward** (a scalar number).
4. Agent updates its policy to maximize cumulative reward over time.
5. Repeat.

This is formalized as a **Markov Decision Process (MDP)**:
- **S**: set of states (what the agent can observe)
- **A**: set of actions (what the agent can do)
- **R(s, a)**: reward function (immediate feedback for taking action `a` in state `s`)
- **P(s'|s, a)**: transition function (how the environment changes — the agent does NOT know this)
- **gamma**: discount factor (0-1, how much to value future vs. immediate rewards)

### Key RL concepts

**Policy (pi)**: the agent's strategy — maps observations to actions. Can be deterministic (`pi(s) = a`) or stochastic (`pi(a|s) = probability`). In deep RL, this is a neural network.

**Value function V(s)**: the expected total future reward from state `s` if following the current policy. Used to evaluate how "good" a state is. "Am I in a good position right now?"

**Action-value function Q(s, a)**: the expected total future reward from taking action `a` in state `s`, then following the policy. "How good is this specific action in this situation?"

**Advantage A(s, a) = Q(s, a) - V(s)**: how much better action `a` is compared to the average action in state `s`. This is the key quantity PPO uses — it asks "was this action better or worse than average?"

**Episode**: one complete run from start to terminal state (e.g., one 60-second game round). The agent learns from many episodes.

**Trajectory / rollout**: the sequence of (state, action, reward) tuples collected during an episode. This is the training data for on-policy algorithms.

**On-policy vs off-policy**:
- On-policy (PPO, A2C): learns from data collected by the current policy. Cannot reuse old data — must collect fresh trajectories each training iteration. Simpler and more stable.
- Off-policy (SAC, DQN, TD3): can learn from data collected by older policies (stored in a replay buffer). More sample-efficient but harder to tune.

**Exploration vs exploitation**: the agent must balance trying new actions (exploration) with using actions it knows are good (exploitation). Too much exploration = random behavior. Too much exploitation = stuck in a local optimum.

### Why RL for game bots?

Games are ideal RL environments because:
- Clear reward signals (score, win/loss)
- Fast simulation (thousands of episodes per minute)
- No real-world consequences (safe to explore bad strategies)
- Deterministic physics (reproducible for debugging)
- The agent can discover strategies humans haven't thought of

Traditional game AI uses handcrafted heuristics (if-then rules). RL-trained bots can:
- Adapt to opponent behavior
- Discover emergent strategies
- Scale difficulty continuously (partially-trained models are "medium" difficulty)
- Improve indefinitely with more training

## Part 2: Policy Gradient Methods and PPO

### Why policy gradients?

There are two main families of RL algorithms:
- **Value-based** (DQN): learn Q(s,a), then pick the action with highest Q. Works well for discrete actions but struggles with continuous action spaces.
- **Policy gradient** (PPO, A2C, SAC): directly learn the policy function `pi(a|s)`. Works naturally with continuous actions. The policy network outputs action probabilities (or means/variances for continuous actions).

For a game where the bot outputs continuous movement (x, y) and a fire decision, policy gradients are the natural choice.

### REINFORCE — the simplest policy gradient

The fundamental insight: if an action led to high reward, increase its probability. If it led to low reward, decrease it.

The gradient update rule:
```
nabla J = E[nabla log pi(a|s) * R]
```

In English: adjust the policy parameters in the direction that makes high-reward actions more likely.

Problems with REINFORCE:
- **High variance**: reward can vary wildly between episodes, making updates noisy.
- **Sample inefficient**: uses each trajectory once, then throws it away.
- **No value baseline**: cannot distinguish "this action was good" from "this whole episode was good."

### PPO — Proximal Policy Optimization

PPO (Schulman et al., 2017) is the most widely-used RL algorithm for continuous control. It fixes REINFORCE's problems:

1. **Advantage estimation**: instead of raw reward, uses `A(s,a)` — how much better was this action than average? This dramatically reduces variance. Computed using **GAE (Generalized Advantage Estimation)**, which blends one-step and multi-step advantage estimates.

2. **Clipped objective**: prevents the policy from changing too much in one update. The key idea:
   ```
   ratio = pi_new(a|s) / pi_old(a|s)
   loss = min(ratio * A, clip(ratio, 1-eps, 1+eps) * A)
   ```
   If the advantage is positive (good action), the ratio is clipped to at most `1+eps`, preventing the policy from becoming too confident. If negative (bad action), clipped to at least `1-eps`. This keeps updates "proximal" (close) to the old policy.

3. **Multiple epochs**: PPO reuses the same batch of collected data for multiple gradient steps (typically 10 epochs), unlike REINFORCE which uses data once. This is more sample-efficient while the clipping ensures stability.

4. **Entropy bonus**: adds a small bonus for keeping the policy stochastic (high-entropy), which encourages exploration. Without this, the policy collapses to always choosing the same action and stops learning.

### PPO training loop (high-level)

```
for each training iteration:
    1. Collect N steps of experience using current policy
       → store (obs, action, reward, done) tuples
    2. Compute advantages using GAE
    3. For K epochs:
       - Sample mini-batches from collected data
       - Compute clipped policy loss + value loss + entropy bonus
       - Update network weights via gradient descent
    4. Discard collected data (on-policy — cannot reuse)
    5. Log metrics to TensorBoard
```

### PPO hyperparameters explained

| Parameter | Default | What it does |
|-----------|---------|-------------|
| `learning_rate` | 3e-4 | Step size for gradient updates. Too high = unstable, too low = slow learning |
| `n_steps` | 2048 | Steps to collect before each policy update. Larger = more stable but slower |
| `batch_size` | 64 | Mini-batch size for gradient updates within each epoch |
| `n_epochs` | 10 | How many times to reuse collected data per update |
| `gamma` | 0.99 | Discount factor. 0.99 = values rewards ~100 steps ahead. Lower = more myopic |
| `gae_lambda` | 0.95 | GAE smoothing. 1.0 = high variance, low bias. 0.0 = low variance, high bias |
| `clip_range` | 0.2 | How far the new policy can deviate from the old. Smaller = more conservative |
| `ent_coef` | 0.01 | Entropy bonus coefficient. Higher = more exploration |
| `net_arch` | [64, 64] | Hidden layer sizes for the policy/value networks |

Start with defaults. Only tune if training stalls or is unstable.

### Other algorithms worth knowing

**SAC (Soft Actor-Critic)**: off-policy, continuous actions. More sample-efficient than PPO but harder to tune. Uses a replay buffer and entropy regularization. Good when you can't afford to collect lots of fresh data.

**A2C (Advantage Actor-Critic)**: synchronous version of A3C. Simpler than PPO (no clipping), less stable. Rarely preferred over PPO in practice.

**DQN (Deep Q-Network)**: value-based, discrete actions only. Not suitable for continuous movement control without discretization.

**For this project**: start with PPO. It's the best balance of simplicity, stability, and performance for continuous game control.

## Part 3: The Gymnasium Interface

### What is Gymnasium?

Gymnasium (formerly OpenAI Gym) is the standard Python API for RL environments. It defines a simple interface that any environment must implement, and any RL algorithm can train on.

Docs: https://gymnasium.farama.org/index.html

### The Env interface

Every Gymnasium environment is a Python class with these methods:

```python
import gymnasium as gym
from gymnasium import spaces
import numpy as np

class MyGameEnv(gym.Env):
    def __init__(self):
        super().__init__()
        # Define what actions look like
        self.action_space = spaces.Box(low=-1, high=1, shape=(3,), dtype=np.float32)
        # Define what observations look like
        self.observation_space = spaces.Box(low=-1, high=1, shape=(10,), dtype=np.float32)

    def reset(self, seed=None, options=None):
        """Start a new episode. Return (observation, info)."""
        super().reset(seed=seed)
        # Initialize game state...
        obs = self._get_obs()
        return obs, {}

    def step(self, action):
        """Take one step. Return (observation, reward, terminated, truncated, info)."""
        # Apply action to game...
        # Advance simulation...
        obs = self._get_obs()
        reward = self._compute_reward()
        terminated = False  # True if episode ended naturally (e.g., player died)
        truncated = False   # True if episode ended by time limit
        return obs, reward, terminated, truncated, {}
```

### Spaces — defining what's valid

**`spaces.Box(low, high, shape)`**: continuous values in a range. Use for:
- Positions normalized to [-1, 1]
- Movement commands in [-1, 1]
- Any float-valued input/output

**`spaces.Discrete(n)`**: one of n integers {0, 1, ..., n-1}. Use for:
- Choosing one of n discrete actions (move up/down/left/right)

**`spaces.MultiBinary(n)`**: n binary values. Use for:
- Multiple on/off switches (fire, jump, crouch)

**`spaces.Dict({...})`**: named sub-spaces. Use for:
- Complex observations with different types (image + vector)

**`spaces.MultiDiscrete([n1, n2, ...])`**: multiple discrete values. Use for:
- Game controller with multiple independent buttons

For our arena game: `Box(3)` for actions (move_x, move_y, fire_intent) and `Box(83)` for observations (self state + padded opponent states + nearest-10 projectiles + global state).

Docs: https://gymnasium.farama.org/api/spaces/

### terminated vs truncated

This distinction matters:
- **terminated**: the episode ended due to game logic (player died, goal reached). The final state is a true terminal state.
- **truncated**: the episode was cut short by a time limit. The agent would have continued if given more time. The value function should NOT be zero at truncation (the agent can still expect future reward).

For our game: a 60-second round ends with `truncated=True` (time limit), not `terminated=True`.

### The step cycle

```
obs, info = env.reset()
done = False
while not done:
    action = agent.predict(obs)
    obs, reward, terminated, truncated, info = env.step(action)
    done = terminated or truncated
```

This is exactly what SB3 does internally during `model.learn()`.

Docs: https://gymnasium.farama.org/introduction/create_custom_env/

### Frame skipping

Running the agent at the same frequency as the simulation (60 Hz) is wasteful — actions at 16ms granularity are noisy and make credit assignment hard. **Frame skipping** repeats the last action for N simulation ticks before requesting a new decision.

```python
def step(self, action):
    total_reward = 0
    for _ in range(self.frame_skip):
        self._apply_action(action)
        self._tick_simulation()
        total_reward += self._compute_reward()
    obs = self._get_obs()
    return obs, total_reward, terminated, truncated, {}
```

For our game at 60 Hz with frame_skip=3: the agent decides at 20 Hz (1200 decisions per 60s round), which matches the snapshot broadcast rate.

## Part 4: Observation Design

### Principles

The observation is what the agent "sees" — it's the input to the neural network. Good observation design is critical.

**Normalize everything to [-1, 1] or [0, 1]**: neural networks learn best when inputs are in a similar range. Raw pixel positions (0-2000) would dominate normalized angles (0-2*pi).

**Include only information the agent needs**: more dimensions = harder to learn. Don't include game metadata that doesn't affect decisions.

**Make it permutation-stable**: if opponents can appear in any order, sort them (e.g., by distance). Otherwise the network sees the same game state as different observations depending on arbitrary ordering.

**Handle variable-size inputs**: RL networks need fixed-size inputs. If the number of opponents varies, use padding with a "present" flag.

### Example for our arena game

```
Observation vector (83 floats):

Self (3 values):
  [0] x_norm         = x / arena_width                 # [0, 1]
  [1] y_norm         = y / arena_height                # [0, 1]
  [2] gun_angle_norm = gun_angle / (2*pi)              # [0, 1]

Per opponent (5 values x 5 slots = 25):
  [3+5i+0] relative_dx          = dx / arena_diagonal  # [-1, 1]
  [3+5i+1] relative_dy          = dy / arena_diagonal  # [-1, 1]
  [3+5i+2] distance             = dist / arena_diagonal # [0, 1]
  [3+5i+3] angle_to_target      = angle / (2*pi)       # [0, 1]
  [3+5i+4] opponent_gun_angle   = angle / (2*pi)       # [0, 1]

Per projectile (5 values x 10 slots = 50):
  [28+5j+0] proj_rel_dx         = dx / arena_diagonal  # [-1, 1]
  [28+5j+1] proj_rel_dy         = dy / arena_diagonal  # [-1, 1]
  [28+5j+2] proj_vel_dx         = vx / max_proj_speed  # [-1, 1]
  [28+5j+3] proj_vel_dy         = vy / max_proj_speed  # [-1, 1]
  [28+5j+4] proj_present        = 1.0 if occupied      # {0, 1}

Global (5 values):
  [78] round_progress = tick / max_ticks               # [0, 1]
  [79-82] phase one-hot (WAITING, ACTIVE, ROUND_END, COUNTDOWN)

Opponents sorted by distance to self (nearest first).
Projectiles sorted by distance to self (nearest first).
Empty slots filled with zeros, present flag = 0.0.
```

### What NOT to include

- Player IDs or names (categorical, not useful)
- Absolute tick count (unbounded, use normalized progress instead)
- Phase (the env only steps during ACTIVE, so it's always the same)
- Score (reward signal handles this — including score in obs can cause reward hacking)

### Observation parity between training and inference

During training, the observation is built from `RoomState` (direct access to all fields).
During inference in the live game server, the observation is built from `BotWorldView` (the same data a human client sees).

These must produce identical observations for the trained policy to work. If training uses velocity but `BotWorldView` doesn't include velocity, the policy will fail at inference. Either extend `BotWorldView` to include velocity, or don't use velocity during training.

## Part 5: Action Design

### Continuous vs discrete

**Continuous** (`Box`): the network outputs a mean and standard deviation for each action dimension. Actions are sampled from a Gaussian distribution during training (for exploration) and use the mean during evaluation (deterministic).

```python
action_space = spaces.Box(low=-1, high=1, shape=(3,), dtype=np.float32)
# Network outputs: [move_x_mean, move_y_mean, fire_mean]
# Training: sample from N(mean, std)
# Inference: use mean directly
```

**Discrete** (`Discrete` or `MultiDiscrete`): the network outputs a probability for each possible action. Sampled categorically during training.

```python
# 9 movement directions x 2 fire states = 18 actions
action_space = spaces.Discrete(18)
```

**For this project**: continuous `Box(3)` is recommended.
- `action[0:2]` = movement direction (continuous is natural for 2D movement)
- `action[2]` = fire intent (threshold at 0: fire if > 0, don't fire if <= 0)

This is simpler than a hybrid space and PPO handles it well.

### Action clipping

The network can output values outside [-1, 1]. SB3 clips actions to the action space bounds automatically, but it's good practice to also clip in your env's `step()` method:

```python
move_x = float(np.clip(action[0], -1.0, 1.0))
move_y = float(np.clip(action[1], -1.0, 1.0))
fire = bool(action[2] > 0.0)
```

## Part 6: Reward Design

### The reward signal drives everything

The reward function is the most important design decision in RL. It defines what "good" means. A bad reward function produces agents that optimize for the wrong thing.

**Sparse rewards**: only give reward when something significant happens (hit an opponent: +1, get hit: -1). Accurate but hard to learn from — the agent takes thousands of random actions before stumbling into a reward.

**Dense / shaped rewards**: give small intermediate rewards for progress toward the goal. Easier to learn from but risky — the agent might exploit the shaping signal without achieving the real objective (**reward hacking**).

Docs: https://gibberblot.github.io/rl-notes/single-agent/reward-shaping.html

### Potential-based reward shaping

The theoretically safe way to shape rewards: define a "potential function" `phi(s)` and add `gamma * phi(s') - phi(s)` to the reward. This is guaranteed to preserve the optimal policy (the agent will eventually learn the same behavior as with unshaped rewards, just faster).

In practice, many practitioners use simpler ad-hoc shaping and rely on the core reward dominating the shaped rewards in magnitude.

### Reward design for our arena game

**Core rewards** (these define the true objective):
| Event | Reward | Why |
|-------|--------|-----|
| Hit opponent with projectile | +1.0 | Primary objective |
| Got hit by projectile | -1.0 | Avoid damage |

**Shaping rewards** (speed up learning, keep small):
| Signal | Reward | Why |
|--------|--------|-----|
| Gun aimed at opponent (within ~15 deg) | +0.02/step | Encourages learning fire timing |
| Near arena wall | -0.005/step | Discourages wall-hugging (limits mobility) |
| Survival | +0.001/step | Mild signal to stay alive |

**Key principles**:
- Shaping magnitudes should be 10-100x smaller than core rewards
- Add a config flag to disable shaping entirely (for ablation experiments)
- Monitor shaped vs core reward separately in TensorBoard
- If the agent learns to maximize shaping without improving score, reduce shaping

### Common reward pitfalls

**Reward hacking**: agent finds unintended ways to get reward. E.g., if you reward "time spent near opponent," the agent might circle opponents without ever shooting.

**Reward cliff**: reward changes dramatically at a threshold. E.g., rewarding only direct hits means the agent gets zero signal for near-misses. Use smooth shaping to bridge the gap.

**Conflicting signals**: rewarding both aggression (+distance moved toward opponent) and survival (+time alive) can confuse the agent. Keep signals complementary.

## Part 7: Stable-Baselines3 (SB3)

### What is SB3?

SB3 is a library of reliable RL algorithm implementations in PyTorch. It handles all the neural network training, data collection, and optimization — you just provide a Gymnasium environment.

GitHub: https://github.com/DLR-RM/stable-baselines3
Docs: https://stable-baselines3.readthedocs.io/en/master/guide/quickstart.html

### Training in 5 lines

```python
from stable_baselines3 import PPO

env = MyGameEnv()
model = PPO("MlpPolicy", env, verbose=1)
model.learn(total_timesteps=1_000_000)
model.save("my_model")
```

### Loading and using a trained model

```python
model = PPO.load("my_model")
obs, _ = env.reset()
while True:
    action, _ = model.predict(obs, deterministic=True)
    obs, reward, terminated, truncated, _ = env.step(action)
    if terminated or truncated:
        break
```

### MlpPolicy

`"MlpPolicy"` means a multi-layer perceptron (fully connected neural network). This is the right choice for vector observations (our 83-float observation). Use `"CnnPolicy"` only for image observations.

The default architecture is two hidden layers of 64 units each. For our game, `[256, 256]` is recommended (more capacity for the spatial reasoning needed):

```python
model = PPO("MlpPolicy", env, policy_kwargs=dict(net_arch=[256, 256]))
```

### Vectorized environments

SB3 can run multiple environment copies in parallel to collect data faster:

```python
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv

# Sequential (simple, good for debugging)
env = DummyVecEnv([lambda: MyGameEnv() for _ in range(4)])

# Parallel (separate processes, faster)
env = SubprocVecEnv([lambda: MyGameEnv() for _ in range(4)])

model = PPO("MlpPolicy", env)
model.learn(total_timesteps=1_000_000)  # 4x faster data collection
```

### Callbacks

Callbacks let you hook into the training loop for logging, saving, and curriculum changes:

```python
from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback

eval_callback = EvalCallback(
    eval_env,
    eval_freq=10_000,       # evaluate every 10k steps
    n_eval_episodes=5,
    best_model_save_path="./best_model",
)

checkpoint_callback = CheckpointCallback(
    save_freq=50_000,       # save every 50k steps
    save_path="./checkpoints",
)

model.learn(
    total_timesteps=1_000_000,
    callback=[eval_callback, checkpoint_callback],
)
```

### TensorBoard monitoring

SB3 logs metrics automatically when you provide a log directory:

```python
model = PPO("MlpPolicy", env, tensorboard_log="./tb_logs")
model.learn(total_timesteps=1_000_000)
```

View with: `tensorboard --logdir ./tb_logs`

Key metrics to watch:
- `rollout/ep_rew_mean`: average episode reward (should increase over training)
- `rollout/ep_len_mean`: average episode length
- `train/policy_loss`: should be small and stable (not diverging)
- `train/value_loss`: should decrease over time
- `train/entropy_loss`: should decrease slowly (policy becoming more confident)
- `train/approx_kl`: should stay below 0.05 (policy not changing too fast)

### Tips and tricks

From the official SB3 tips page (https://stable-baselines3.readthedocs.io/en/master/guide/rl_tips.html):

- **Normalize observations**: use `VecNormalize` wrapper to automatically normalize obs and rewards. This often makes training much faster.
- **Start simple**: get a basic env working with default hyperparameters before tuning.
- **Check your env**: use `from stable_baselines3.common.env_checker import check_env; check_env(env)` to validate your environment.
- **Look at learning curves**: if reward flatlines early, try more exploration (`ent_coef`), different reward shaping, or a different observation design.
- **Don't tune hyperparameters first**: fix your environment and reward design first. Hyperparameter tuning is the last resort.

### Custom environments with SB3

Full guide: https://stable-baselines3.readthedocs.io/en/master/guide/custom_env.html
Interactive tutorial: https://colab.research.google.com/github/araffin/rl-tutorial-jnrr19/blob/sb3/5_custom_gym_env.ipynb

## Part 8: Training Pipeline Architecture

### The headless simulation approach

For offline training, we don't need WebSockets, FastAPI, or a browser. We run the game simulation headlessly — just the physics engine in a tight Python loop.

The key insight: the game server already has clean, separated subsystems (PlayerSystem, ProjectileSystem, ScoreSystem). The Gymnasium env reuses these directly, bypassing the async/networking layer.

```
Training pipeline:
  train.py → ArenaEnv.step() → PlayerSystem + ProjectileSystem + ScoreSystem
                                 (same code as live game server)

Live game server:
  RoomTicker._tick() → BotSystem + PlayerSystem + ProjectileSystem + ScoreSystem
                        (async, with WebSocket broadcast)
```

### Env architecture

```python
class ArenaEnv(gymnasium.Env):
    """Wraps the arena game as a Gymnasium environment.

    The RL agent controls one player. Opponents are heuristic bots
    using the existing BotSystem.
    """

    def __init__(self, config):
        # Reuse actual game subsystems
        self.player_system = PlayerSystem(arena, movement_config, combat_config)
        self.projectile_system = ProjectileSystem(...)
        self.bot_system = BotSystem(...)  # controls opponents

        # The agent is a "human" player (is_bot=False)
        # so BotSystem spawns opponents to play against

    def step(self, action):
        # 1. Apply agent's action to its Player object
        # 2. Compute heuristic bot actions via BotSystem
        # 3. Apply bot actions to their Player objects
        # 4. Step physics (PlayerSystem.step_players)
        # 5. Update projectiles (ProjectileSystem.update)
        # 6. Compute reward from score changes + shaping
        # 7. Return (obs, reward, terminated, truncated, info)
```

### Curriculum learning

Start training against easy opponents, then increase difficulty as the agent improves. This prevents the agent from being overwhelmed early and ensures it develops foundational skills (movement, fire timing) before facing harder challenges.

```
Stage 1 (0-200k steps):    1-2 easy bots      → learn basic movement and fire timing
Stage 2 (200k-500k steps): 2-3 medium bots    → learn positioning and evasion
Stage 3 (500k+ steps):     3+ hard bots       → learn competitive play
```

Implemented as an SB3 callback that reconfigures the environment at stage boundaries.

### Model export and inference

After training, the model must run inside the live game server. Two approaches:

**Approach A: Load SB3 model directly**
```python
from stable_baselines3 import PPO
model = PPO.load("models/rl_bot.zip")
action, _ = model.predict(obs, deterministic=True)
```
Pros: simple, identical behavior to training. Cons: adds PyTorch (~2GB) as a game server dependency.

**Approach B: Export to ONNX**
```python
import onnxruntime as ort
session = ort.InferenceSession("models/rl_bot.onnx")
action = session.run(None, {"obs": obs})[0]
```
Pros: lightweight runtime (~20MB), no PyTorch needed. Cons: extra export step, slight complexity.

For experimentation, Approach A is recommended (simplicity). Optimize to ONNX later if deployment size matters.

## Part 9: Debugging and Evaluation

### Common failure modes

**Agent does nothing**: reward shaping may penalize action. Check that idle behavior doesn't accumulate more reward than active play.

**Agent spins in circles**: movement reward may dominate fire reward. Reduce movement shaping.

**Agent learned to exploit shaping**: wall-avoidance reward might cause the agent to sit in the center doing nothing. Monitor core vs shaped reward separately.

**Reward flatlines at zero**: environment bug — actions might not be applied correctly, or observations might be wrong. Add assertions and logging.

**Training is unstable (reward oscillates wildly)**: try reducing learning rate, increasing `n_steps`, or reducing `clip_range`.

### Evaluation best practices

- **Evaluate deterministically**: during evaluation, use `model.predict(obs, deterministic=True)` — no exploration noise.
- **Evaluate against held-out opponents**: don't evaluate against the same difficulty used for training.
- **Compare against baselines**: track the RL agent's score against heuristic bots of each difficulty.
- **Record episodes**: save trajectories for manual review. Watching the agent play reveals issues metrics miss.
- **Ablation studies**: try removing each shaped reward component to understand its contribution.

### Metrics to track

| Metric | Where | What it tells you |
|--------|-------|------------------|
| Episode reward (mean) | TensorBoard | Overall learning progress |
| Episode length | TensorBoard | Is the agent surviving longer? |
| Hit rate | Custom logging | Fraction of fired shots that hit |
| Death rate | Custom logging | How often the agent gets hit |
| Score vs easy/medium/hard | Evaluation | Competitive performance |
| Shaped vs core reward | Custom logging | Is shaping dominating? |

## Part 10: Reference Links

### Essential reading (start here)
- [Gymnasium: Create a Custom Environment](https://gymnasium.farama.org/introduction/create_custom_env/) — how to wrap any game as a Gym env
- [SB3: Using Custom Environments](https://stable-baselines3.readthedocs.io/en/master/guide/custom_env.html) — connecting your env to SB3
- [SB3: Getting Started](https://stable-baselines3.readthedocs.io/en/master/guide/quickstart.html) — train your first agent
- [SB3 Custom Env Colab Notebook](https://colab.research.google.com/github/araffin/rl-tutorial-jnrr19/blob/sb3/5_custom_gym_env.ipynb) — hands-on interactive tutorial

### Algorithm deep-dives
- [PPO Docs (SB3)](https://stable-baselines3.readthedocs.io/en/master/modules/ppo.html) — PPO API reference and implementation details
- [PyTorch PPO Tutorial](https://docs.pytorch.org/tutorials/intermediate/reinforcement_ppo.html) — build PPO from scratch in PyTorch
- [PPO with SB3 Complete Guide](https://www.reinforcementlearningpath.com/the-complete-practical-guide-to-ppo-with-stable-baselines3) — practical end-to-end PPO guide

### Practical tips
- [SB3: RL Tips and Tricks](https://stable-baselines3.readthedocs.io/en/master/guide/rl_tips.html) — official troubleshooting and best practices
- [SB3 Hyperparameter Tuning](https://rl-baselines3-zoo.readthedocs.io/en/master/guide/tuning.html) — automated tuning with Optuna
- [Reward Shaping — Mastering RL](https://gibberblot.github.io/rl-notes/single-agent/reward-shaping.html) — theory and best practices for reward design

### Tutorials (game-focused)
- [Train RL to Play a Game with PPO (Lightning AI)](https://lightning.ai/pages/community/tutorial/how-to-train-reinforcement-learning-model-to-play-game-using-proximal-policy-optimization-ppo-algorithm/) — full walkthrough for game bots
- [RL with Gymnasium: A Practical Guide (DataCamp)](https://www.datacamp.com/tutorial/reinforcement-learning-with-gymnasium) — RL fundamentals with code
- [Custom Gym Env + YouTube Playlist](https://github.com/johnnycode8/gym_custom_env) — step-by-step video tutorials
- [Intro to RL with Gymnasium and SB3 (DigiKey)](https://www.digikey.com/en/maker/projects/intro-to-reinforcement-learning-using-gymnasium-and-stable-baselines3/28c6602f5d1e4ce1b5a90642a1ac7efc) — beginner-friendly hardware + RL tutorial

### API reference
- [Gymnasium Spaces API](https://gymnasium.farama.org/api/spaces/) — all space types and usage
- [Gymnasium Env API](https://gymnasium.farama.org/api/env/) — base class documentation
- [SB3 Examples](https://stable-baselines3.readthedocs.io/en/master/guide/examples.html) — cookbook of common patterns
