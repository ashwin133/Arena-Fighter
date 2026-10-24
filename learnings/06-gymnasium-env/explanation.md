# Topic 6: Gymnasium Env Interface

## First Principles: Why a Standard Interface?

Every RL problem looks the same from the agent's perspective:

```
observe → decide → act → get reward → repeat
```

**Gymnasium** (maintained by the Farama Foundation, successor to OpenAI Gym)
defines a universal API for this loop. Any RL algorithm that speaks this API can
work with any environment that implements it.

```
┌──────────────────┐         ┌──────────────────┐
│   RL Algorithm   │         │   Environment    │
│   (PPO, SAC,     │  reset  │   (CartPole,     │
│    DQN, etc.)    │ ──────> │    Atari,        │
│                  │ <────── │    Arena Fighter) │
│                  │   obs   │                  │
│                  │         │                  │
│                  │  step   │                  │
│                  │ ──────> │                  │
│                  │ <────── │                  │
│                  │ obs,r,d │                  │
└──────────────────┘         └──────────────────┘
```

If our TrainingRunner implements the Gymnasium Env API, we can swap PPO for any
other algorithm with zero changes to the environment code.

---

## Level 1: The Two Methods

A Gymnasium Env needs just two methods:

### `reset() → (observation, info)`

Start a new episode. Returns the initial observation and an info dict.

```python
obs, info = env.reset()
# obs: numpy array of shape (obs_dim,), e.g. (83,) for our arena
# info: dict with optional metadata, often empty {}
```

### `step(action) → (observation, reward, terminated, truncated, info)`

Take one action. Returns the next state.

```python
obs, reward, terminated, truncated, info = env.step(action)
# obs: numpy array — new observation after the action
# reward: float — immediate reward for this step
# terminated: bool — episode ended naturally (e.g., round over)
# truncated: bool — episode cut short (e.g., max steps reached)
# info: dict — optional debug info (kills, deaths, scores, etc.)
```

**terminated vs truncated**: This distinction matters for bootstrapping.
- Terminated: the episode is truly over (the agent reached a terminal state).
  The value of the next state is 0.
- Truncated: we artificially stopped the episode (hit max steps). The value
  of the next state is NOT 0 — the agent would have kept playing.

In our arena:
- `terminated=True` when the round ends (ROUND_END phase)
- `truncated=True` when max_ticks_per_episode is exceeded (safety limit)

---

## Level 2: Spaces

Environments declare their observation and action spaces. These are used by
algorithms to set up networks and by wrappers for validation.

```python
import gymnasium as gym
import numpy as np

class ArenaEnv(gym.Env):
    def __init__(self):
        super().__init__()

        # What observations look like
        self.observation_space = gym.spaces.Box(
            low=0.0,                          # minimum value per feature
            high=1.0,                         # maximum value per feature
            shape=(83,),                      # 83 features
            dtype=np.float32,
        )

        # What actions look like
        self.action_space = gym.spaces.Box(
            low=np.array([-1.0, -1.0, 0.0]),  # move_x min, move_y min, fire min
            high=np.array([1.0, 1.0, 1.0]),   # move_x max, move_y max, fire max
            dtype=np.float32,
        )
```

### Common Space Types

```python
# Continuous: N floats within bounds
Box(low=-1.0, high=1.0, shape=(3,))        # 3 floats in [-1, 1]

# Discrete: one integer from {0, 1, ..., n-1}
Discrete(4)                                 # one of {0, 1, 2, 3}

# MultiBinary: N binary flags
MultiBinary(5)                              # [0,1,0,1,1] etc.

# MultiDiscrete: multiple independent discrete choices
MultiDiscrete([3, 2])                       # first: {0,1,2}, second: {0,1}

# Dict: named sub-spaces (less common in practice)
Dict({"position": Box(...), "inventory": Discrete(...)})
```

We use `Box` for both observation and action because everything in our game
is continuous.

---

## Level 3: Our Arena Env Wrapper

The `TrainingRunner` already has `reset()` and `step()`. The Gymnasium wrapper
just adapts the interface:

```python
class ArenaEnv(gym.Env):
    """Gymnasium wrapper around TrainingRunner."""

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
        # Gymnasium requires seed and options keyword args
        obs = self.runner.reset()
        return obs, {}  # obs, info

    def step(self, action):
        obs, reward, done, info = self.runner.step(action)
        # Gymnasium splits "done" into terminated and truncated
        terminated = done and info.get("reason") == "round_end"
        truncated = done and info.get("reason") == "max_ticks"
        return obs, reward, terminated, truncated, info
```

**That's the entire SB3 migration adapter.** Once this exists, switching to
Stable Baselines 3 is:

```python
from stable_baselines3 import PPO

env = ArenaEnv(config)
model = PPO("MlpPolicy", env, verbose=1)
model.learn(total_timesteps=1_000_000)
```

---

## Level 4: The Standard Training Loop with Gymnasium

```python
env = gym.make("CartPole-v1")  # or ArenaEnv(config)

for episode in range(1000):
    obs, info = env.reset()
    done = False
    total_reward = 0

    while not done:
        action = agent.select_action(obs)
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        total_reward += reward

    print(f"Episode {episode}: reward = {total_reward}")
```

This is the same loop from Topic 4, just using the Gymnasium API. The point
is that swapping `CartPole-v1` for `ArenaEnv(config)` requires zero changes
to the loop.

---

## Level 5: Wrappers

Gymnasium has a powerful wrapper system for modifying environments without
changing their code:

```python
# Clip actions to valid range
env = gym.wrappers.ClipAction(env)

# Normalize observations to zero mean, unit variance
env = gym.wrappers.NormalizeObservation(env)

# Normalize rewards
env = gym.wrappers.NormalizeReward(env)

# Record video
env = gym.wrappers.RecordVideo(env, video_folder="./videos")

# Time limit
env = gym.wrappers.TimeLimit(env, max_episode_steps=3600)
```

Wrappers stack:
```python
env = ArenaEnv(config)
env = gym.wrappers.ClipAction(env)
env = gym.wrappers.NormalizeObservation(env)
# Now env.step() first clips the action, then normalizes the returned obs
```

We may not need wrappers initially, but they're useful for experimentation
(e.g., "does normalizing observations help learning?").

---

## Level 6: Vectorized Environments

For faster training, you can run multiple environments in parallel:

```python
# 8 environments running in parallel
envs = gym.vector.make("CartPole-v1", num_envs=8)

obs, info = envs.reset()  # obs shape: (8, obs_dim) — 8 observations at once
actions = agent.select_actions(obs)  # batch of 8 actions
obs, rewards, terminated, truncated, info = envs.step(actions)
```

This is how SB3 typically trains — collecting 2048 steps across N parallel
environments before each PPO update. For our arena fighter, this would mean
running 8 simultaneous game simulations.

**For our initial implementation**, we use a single environment. Vectorization
is an optimization for later (it's straightforward once the single-env version
works).

---

## Level 7: How This Fits Our Architecture

```
Phase 1: Raw PyTorch PPO (current plan)
──────────────────────────────────────────
train.py
  └── TrainingRunner.reset() / .step()     # Direct usage, no Gymnasium
  └── PPOAgent.select_action() / .learn()  # Custom PPO

Phase 2: SB3 Migration (future)
──────────────────────────────────────────
train.py
  └── ArenaEnv(config)                     # Gymnasium wrapper
  └── PPO("MlpPolicy", env).learn()       # SB3 PPO

Both share:
  └── TrainingRunner (unchanged)
  └── All production game systems (unchanged)
  └── ObservationBuilder (unchanged)
  └── rewards.py (unchanged)
```

The Gymnasium API is the **seam** that lets us swap the RL algorithm without
touching the environment. This is why the plan specifies the runner's interface
to match Gymnasium from day one.

### What to watch for when supervising

1. **Space shapes match** — if `observation_space.shape` says (83,) but the
   runner returns (84,), SB3 will crash immediately. Easy to catch.
2. **Action bounds are correct** — SB3 clips actions to the space bounds. If
   fire_prob is defined as [0, 1] but the policy outputs [-1, 1], the negative
   values get clipped to 0 (agent never fires).
3. **terminated vs truncated** — getting this wrong silently degrades training.
   If you mark a truncated episode as terminated, the agent thinks the last
   state was worth 0 reward, which is wrong.
4. **Seed handling** — `reset(seed=...)` should make the environment
   deterministic for debugging. Not critical for training but useful for
   reproducing bugs.

---

## Sources

### Must-read
1. [Gymnasium documentation](https://gymnasium.farama.org/) — the authoritative reference
2. [Gymnasium: Make your own environment](https://gymnasium.farama.org/tutorials/gymnasium_basics/environment_creation/) — step-by-step tutorial, directly relevant to our ArenaEnv

### Deeper understanding
3. [Gymnasium Spaces API](https://gymnasium.farama.org/api/spaces/) — all space types explained
4. [Gymnasium Wrappers API](https://gymnasium.farama.org/api/wrappers/) — wrapper reference
5. [SB3: Custom Environments](https://stable-baselines3.readthedocs.io/en/master/guide/custom_env.html) — SB3's guide to using custom Gymnasium envs
