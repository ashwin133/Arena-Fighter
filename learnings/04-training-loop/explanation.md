# Topic 4: Training Loop Mechanics

## First Principles: How RL Training Differs from Supervised Learning

In supervised learning (e.g., image classification), you have a fixed dataset:
```
Dataset: [(image_1, "cat"), (image_2, "dog"), ...]
Training: loop over dataset, compute loss, update weights
```

In RL, there is **no dataset**. The agent generates its own data by interacting
with the environment. And the data distribution changes as the agent improves:

```
Episode 1:  agent acts randomly → collects garbage data → learns a little
Episode 100: agent is slightly better → collects better data → learns more
Episode 10000: agent is skilled → collects expert-level data → fine-tunes
```

This is why RL is harder and slower than supervised learning — and why the
training loop structure matters so much.

---

## Level 1: What is an Episode?

An **episode** is one complete play-through. It starts with a reset and ends
when a terminal condition is met.

In our arena fighter:
```
Episode start:  runner.reset()
                - All players spawned at random positions
                - Scores reset to 0
                - Round phase set to ACTIVE
                - Returns initial observation

Episode middle: loop of runner.step(action)
                - Agent acts, simulation advances one tick (1/60th of a second)
                - Returns (observation, reward, done, info)

Episode end:    done=True when:
                - Round timer expires (round phase → ROUND_END), OR
                - Max ticks reached (3600 ticks = 60 seconds)
```

A typical training run: 10,000 episodes. Each episode: ~3600 steps.
Total: ~36 million steps of simulation.

---

## Level 2: What is a Timestep (Tick)?

One call to `runner.step(action)` advances the game by one **tick**:

```
tick 0:    agent at (100, 200), enemy at (500, 600), no projectiles
tick 1:    agent moved to (102, 198), still no projectiles
tick 2:    agent fired! projectile spawned at (104, 196)
tick 3:    projectile moved, agent moved, enemy moved
...
tick 120:  projectile hits enemy → reward +1.0 → score increases
...
tick 3600: round timer expires → done=True
```

At 60 Hz, each tick represents 1/60th of a second of game time. But in headless
training, we skip all the waiting — ticks run as fast as the CPU allows.

**Key insight**: In training, time is fake. We just call `step()` in a tight
loop. One "second" of game time takes microseconds of real time.

---

## Level 3: The Episode Loop

The innermost loop — one episode:

```python
obs = runner.reset()                    # Start fresh
done = False
episode_reward = 0.0

while not done:
    action = agent.select_action(obs)   # Policy decides
    next_obs, reward, done, info = runner.step(action)  # Simulate one tick

    agent.store_transition(             # Remember this experience
        obs=obs,
        action=action,
        reward=reward,
        done=done,
        log_prob=...,                   # For PPO ratio computation
        value=...,                      # For advantage computation
    )

    obs = next_obs
    episode_reward += reward

# Episode is over — time to learn
loss_dict = agent.learn()               # PPO update using stored transitions
```

After `learn()`, the stored transitions are discarded. This is **on-policy**
learning — PPO only uses data from the current policy (not historical data).

---

## Level 4: The Training Loop (Outer)

The outer loop runs many episodes:

```python
for episode in range(num_episodes):
    # 1. Collect one episode of experience
    obs = runner.reset()
    done = False
    episode_reward = 0.0

    while not done:
        action = agent.select_action(obs)
        next_obs, reward, done, info = runner.step(action)
        agent.store_transition(obs, action, reward, done, ...)
        obs = next_obs
        episode_reward += reward

    # 2. Learn from the experience
    loss_dict = agent.learn()

    # 3. Log metrics
    if episode % log_interval == 0:
        print(f"Episode {episode}: reward={episode_reward:.1f}, "
              f"policy_loss={loss_dict['policy_loss']:.4f}")

    # 4. Save checkpoint periodically
    if episode % save_interval == 0:
        agent.save(f"checkpoints/model_ep{episode}.pt")

# 5. Final save
agent.save("checkpoints/model_final.pt")
```

### The Timeline

```
Episode 0     │ reward = -2.0  │ Agent acts randomly, dies a lot
Episode 100   │ reward = -0.5  │ Agent learns to not run into bullets
Episode 500   │ reward = +1.5  │ Agent starts getting some kills
Episode 2000  │ reward = +4.0  │ Agent reliably beats easy bots
Episode 5000  │ reward = +6.0  │ Agent competes with medium bots
Episode 10000 │ reward = +8.0  │ Agent handles hard bots
```

(These numbers are illustrative — actual values depend on opponent difficulty,
arena size, and many other factors.)

---

## Level 5: What Happens Inside `learn()`

After collecting a full episode, `agent.learn()` does:

```
1. Compute advantages (GAE)
   - For each transition (s, a, r, s'):
     - δ = r + γV(s') - V(s)       # TD error
     - A = sum of discounted δ's    # GAE advantage
     - R = A + V(s)                 # Return target

2. PPO update (K=4 epochs)
   For epoch in range(4):
     - Shuffle transitions into mini-batches (batch_size=64)
     - For each mini-batch:
       - Forward pass: get new log_probs, values, entropy
       - Compute ratio: r = exp(new_log_prob - old_log_prob)
       - Clip ratio to [0.8, 1.2]
       - Policy loss = -min(r*A, clipped_r*A)
       - Value loss = (V - R)²
       - Total loss = policy_loss + 0.5*value_loss - 0.01*entropy
       - Backprop and optimizer step

3. Clear transition buffer (on-policy: old data is stale)
```

**Why 4 epochs?** One pass wastes data. Too many passes (>10) leads to
overfitting on the episode. 4 is the standard from the PPO paper.

**Why clear the buffer?** PPO is on-policy. After updating the network weights,
the old transitions were collected under a different policy. Using them would
violate PPO's assumptions. (Off-policy algorithms like SAC can reuse old data.)

---

## Level 6: Convergence and Diagnostics

How do you know training is working?

### Metrics to track

| Metric | Healthy range | Warning sign |
|--------|--------------|--------------|
| Episode reward (mean) | Trending up | Flat or decreasing |
| Policy loss | Small, stable | Large spikes or NaN |
| Value loss | Decreasing | Stuck high or increasing |
| Entropy | Slowly decreasing | Drops to 0 immediately |
| Clip fraction | 10-30% | 0% or >50% |
| Episode length | Varies | Always max (agent never dies OR never kills) |
| KL divergence | < 0.05 | > 0.1 means too-large updates |

### Common failure modes

**1. Reward stays at 0**
- Agent never encounters a kill/death
- Fix: smaller arena, more opponents, or add shaping rewards

**2. Reward oscillates wildly**
- Policy changes too much between updates
- Fix: decrease learning rate, decrease clip epsilon

**3. Entropy collapses to 0**
- Agent committed to one action too early
- Fix: increase entropy coefficient, decrease learning rate

**4. Value loss stays high**
- Value network can't predict returns
- Fix: larger value network, lower gamma, longer training

**5. Training is very slow**
- Bottleneck is likely `runner.step()`, not `learn()`
- Profile: how many steps/second? Should be 5-10k+ for our headless runner

---

## Level 7: How This Maps to Our Codebase

```
train.py                    # Outer loop: episodes, logging, checkpoints
  │
  ├── TrainingRunner        # Inner loop: reset/step
  │     ├── reset()         # Creates initial game state
  │     └── step(action)    # Advances one tick, returns (obs, reward, done, info)
  │
  ├── PPOAgent              # Learning
  │     ├── select_action() # Forward pass through policy net
  │     ├── store_transition()  # Buffer management
  │     └── learn()         # GAE + PPO update + buffer clear
  │
  └── TrainingConfig        # All hyperparameters
        ├── num_episodes    # How many episodes to train
        ├── max_ticks_per_episode  # Episode length cap
        ├── log_interval    # How often to print metrics
        └── ...
```

### What to watch for when supervising

1. **Steps per second** — headless training should be >5k steps/sec. If slower,
   there's a bottleneck (probably in the simulation systems).
2. **Reward trending up over hundreds of episodes** — not every episode will be
   higher, but the moving average should increase.
3. **Checkpoint files being created** — verify saves work early; losing 10k
   episodes of training to a save bug is painful.
4. **Memory usage stable** — if it grows per episode, there's a leak (probably
   transition buffer not being cleared).

---

## Sources

### Must-read
1. [Spinning Up: Running PPO](https://spinningup.openai.com/en/latest/algorithms/ppo.html#pseudocode) — the pseudocode maps directly to our loop
2. [CleanRL: PPO implementation](https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/ppo.py) — single-file, heavily commented reference implementation

### Deeper understanding
3. [The 37 Implementation Details of PPO](https://iclr-blog-track.github.io/2022/03/25/ppo-implementation-details/) — covers every implementation detail
4. [Debugging RL](https://andyljones.com/posts/rl-debugging.html) — excellent guide for diagnosing training issues
