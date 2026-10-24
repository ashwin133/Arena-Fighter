# Topic 1: PPO (Proximal Policy Optimization)

## First Principles: What is Reinforcement Learning?

Imagine teaching a dog a trick. You can't explain the trick — you can only reward
good behavior and let the dog figure it out through trial and error. That's RL.

The formal setup has three parts:

```
Agent  ──action──>  Environment
  ^                     │
  └──(observation,      │
      reward)───────────┘
```

- **Agent**: the decision-maker (our neural network)
- **Environment**: the arena game
- **Observation**: what the agent sees (positions, angles — Topic 2)
- **Action**: what the agent does (move, fire — Topic 2)
- **Reward**: a number saying how good/bad that was (Topic 3)

The agent's goal: maximize **total reward over time**, not just immediate reward.

---

## Level 1: The Policy

A **policy** is a function that maps observations to actions:

```
policy(observation) → action
```

A random policy picks random actions. A good policy picks actions that lead to
high total reward. We represent the policy as a neural network (Topic 5) with
learnable parameters (weights).

**Key notation**:
- π(a|s) = probability of taking action `a` in state `s`
- π_θ = policy with parameters θ (the neural network weights)

The entire goal of PPO is: **find the θ that maximizes expected total reward**.

---

## Level 2: Policy Gradients (REINFORCE)

How do we improve θ? We use **gradient ascent** — nudge the parameters in the
direction that increases expected reward.

The **policy gradient theorem** says:

```
∇J(θ) = E[ ∇log π_θ(a|s) × R ]
```

In English:
- For each action the agent took, compute how much changing θ would change the
  probability of that action (that's ∇log π_θ)
- Multiply by how much total reward followed (R)
- If R was high → make that action more likely
- If R was low → make that action less likely

This is the **REINFORCE** algorithm (1992). It works but has problems:
1. **High variance**: R can swing wildly between episodes
2. **No credit assignment**: every action gets credit for the whole episode's reward

See `examples/01_policy_gradient_basics.py` for a working REINFORCE implementation.

---

## Level 3: Baselines and Advantage

To reduce variance, we subtract a **baseline** from R. The most common baseline
is the **value function** V(s) — the expected future reward from state s.

```
V(s) = E[total future reward | starting from state s]
```

The **advantage** is how much better an action was compared to the average:

```
A(s, a) = Q(s, a) - V(s)
```

Where Q(s,a) = expected reward from taking action a in state s, then following
the policy. In practice, we estimate the advantage using **GAE** (Generalized
Advantage Estimation):

```
A_t = δ_t + (γλ)δ_{t+1} + (γλ)²δ_{t+2} + ...

where δ_t = r_t + γV(s_{t+1}) - V(s_t)    (TD error)
```

- **γ (gamma = 0.99)**: discount factor — how much to care about future rewards
  (0.99 means rewards 100 steps away are worth ~37% of immediate rewards)
- **λ (lambda = 0.95)**: GAE smoothing — trades off bias vs variance
  (1.0 = pure Monte Carlo, 0.0 = pure TD, 0.95 = good default)

This gives us a lower-variance policy gradient:

```
∇J(θ) = E[ ∇log π_θ(a|s) × A(s, a) ]
```

See `examples/02_advantage_estimation.py` for GAE computation.

---

## Level 4: The Problem PPO Solves

Vanilla policy gradients have a critical issue: **one bad update can ruin the
policy**, and you can't recover because the new (bad) policy collects bad data
which leads to worse updates. It's a death spiral.

The root cause: we're using data collected by the OLD policy to update to a NEW
policy. If the new policy is very different from the old one, the update is
unreliable.

**TRPO** (Trust Region Policy Optimization, 2015) solved this by constraining
how much the policy can change per update. But TRPO is complex (requires
computing second-order derivatives).

**PPO** (2017) achieves nearly the same thing with a simple **clipping trick**.

---

## Level 5: PPO's Clipping Mechanism

PPO computes a **ratio** between the new and old policy:

```
r(θ) = π_θ_new(a|s) / π_θ_old(a|s)
```

- If r = 1.0: new policy same as old → no change
- If r = 1.5: new policy makes this action 50% more likely
- If r = 0.5: new policy makes this action 50% less likely

PPO's clipped objective:

```
L_CLIP = min(
    r(θ) × A,                                    # unclipped
    clip(r(θ), 1-ε, 1+ε) × A                     # clipped
)
```

With ε = 0.2, the ratio is clipped to [0.8, 1.2]. This means:

- If A > 0 (action was good): we want to increase r, but clip prevents r > 1.2
  → policy can't change too much toward this action
- If A < 0 (action was bad): we want to decrease r, but clip prevents r < 0.8
  → policy can't change too much away from this action

The `min()` is pessimistic — it takes whichever is worse for the objective,
preventing the optimizer from exploiting either the clipped or unclipped version.

**Why ε = 0.2?** It's the value from the original PPO paper. Smaller ε = more
conservative updates (safer but slower). Larger ε = more aggressive (faster but
riskier). 0.2 works well across many tasks.

---

## Level 6: Full PPO Algorithm

One full PPO update cycle:

```
1. Collect rollout:
   For N steps (or until episode ends):
     - obs = environment observation
     - action, log_prob = policy.sample(obs)
     - value = value_net(obs)
     - obs', reward, done = environment.step(action)
     - Store (obs, action, log_prob, value, reward, done)

2. Compute advantages:
   - For each timestep, compute GAE advantage A_t
   - Compute returns: R_t = A_t + V(s_t)

3. PPO update (repeat for K epochs):
   - Shuffle the rollout data into mini-batches
   - For each mini-batch:
     a. Compute new log_probs and values under current policy
     b. Compute ratio r(θ) = exp(new_log_prob - old_log_prob)
     c. Policy loss = -min(r×A, clip(r,1-ε,1+ε)×A)
     d. Value loss = (V(s) - R)²
     e. Entropy bonus = -Σ π log π  (encourages exploration)
     f. Total loss = policy_loss + 0.5×value_loss - 0.01×entropy
     g. Backprop and update θ
```

### Why multiple epochs (K=4)?

We collected expensive environment data. Rather than using it once, we squeeze
more learning out of it by making 4 passes over the same data. The clipping
prevents us from going too far even with multiple passes.

### Why entropy bonus?

Without it, the policy quickly becomes deterministic (always picking one action).
The entropy bonus rewards having a spread-out action distribution, which
encourages the agent to keep exploring.

See `examples/03_ppo_cartpole.py` for a complete working PPO on CartPole.

---

## Level 7: PPO in Our Arena Fighter

Here's how the abstract concepts map to our game:

| PPO concept | Arena fighter concrete |
|---|---|
| Observation s | 83-float vector (own pos, opponents, projectiles, phase) |
| Action a | 3 floats: move_x, move_y, fire_prob |
| Policy π_θ | MLP: 83 → 128 → 128 → 3 (see Topic 5) |
| Value V(s) | MLP: 83 → 128 → 128 → 1 |
| Reward r | +1 kill, -0.5 death (see Topic 3) |
| Episode | One game round (~60s at 60Hz = 3600 ticks) |
| Rollout | One full episode of transitions |
| Update | After each episode, run 4 PPO epochs |

### What to watch for when supervising

1. **Reward curve should trend up** — if it plateaus at 0, the agent isn't learning
2. **Policy loss should be small** — large spikes mean unstable updates
3. **Entropy should decrease slowly** — too fast = premature convergence, stuck at 0 = no exploration
4. **Value loss should decrease** — means the value net is learning to predict returns
5. **Clip fraction** — fraction of samples where clipping activated. Should be 10-30%. If 0% → ε too large. If 50%+ → learning rate too high.

---

## Sources

### Must-read (in this order)
1. [Spinning Up: Intro to RL](https://spinningup.openai.com/en/latest/spinningup/rl_intro.html) — best intro, ~30 min
2. [Spinning Up: PPO](https://spinningup.openai.com/en/latest/algorithms/ppo.html) — algorithm explanation + pseudocode
3. [The 37 Implementation Details of PPO](https://iclr-blog-track.github.io/2022/03/25/ppo-implementation-details/) — covers every detail, excellent reference

### Deeper understanding
4. [PPO original paper](https://arxiv.org/abs/1707.06347) — short and readable as ML papers go
5. [GAE paper](https://arxiv.org/abs/1506.02438) — explains the advantage estimation math
6. [Lilian Weng: Policy Gradient Algorithms](https://lilianweng.github.io/posts/2018-04-08-policy-gradient/) — comprehensive blog post

### Video
7. [Mutual Information: PPO explained](https://www.youtube.com/watch?v=MEt6rrxH8W4) — clear 20-min video walkthrough
