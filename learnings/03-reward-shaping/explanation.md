# Topic 3: Reward Shaping

## First Principles: What is Reward?

Reward is a single number the environment gives the agent after each action. It's
the ONLY feedback the agent gets. The agent's entire goal is to maximize the sum
of rewards over time.

```
Total return = r_0 + γr_1 + γ²r_2 + γ³r_3 + ...

(γ = 0.99 means future rewards are slightly discounted)
```

Reward design is arguably **the hardest part of applied RL**. The algorithm
optimizes exactly what you tell it to, and agents are terrifyingly creative at
finding shortcuts you didn't anticipate.

---

## Level 1: Sparse vs Dense Rewards

### Sparse Rewards

Only given at significant events:
```
Kill an opponent: +1.0
Die: -0.5
Everything else: 0.0
```

**Pros**: Simple, hard to exploit, clearly aligned with goals.
**Cons**: The agent may go hundreds of steps with zero reward. It's like teaching
someone piano but only saying "good" or "bad" after they finish the whole song.
Learning is very slow because the agent doesn't know which specific actions led
to the outcome.

### Dense Rewards

Given at every step:
```
Every step: small reward for being close to an opponent
Every step: small penalty for being in a corner
Every step: small bonus for aiming at an opponent
```

**Pros**: Faster learning — constant feedback guides the agent.
**Cons**: Risk of reward hacking (see Level 4). The agent optimizes the dense
signal and may never discover the sparse reward.

### Our Approach: Sparse primary + optional dense shaping

```python
# Primary (sparse) — non-negotiable
kill_reward = +1.0 * (curr_score - prev_score)
death_penalty = -0.5 * (curr_deaths - prev_deaths)

# Shaping (dense, optional) — can be toggled
closeness_bonus = +0.01 * delta_closeness_to_nearest
accuracy_bonus = +0.1 * did_hit_opponent
```

The shaping rewards are 10-100x smaller than the primary signals. They nudge
the agent in the right direction but don't overpower the kill/death signals.

---

## Level 2: Credit Assignment

When the agent gets a kill at step 500, which of the preceding 500 actions
deserve credit? This is the **credit assignment problem**.

### Temporal credit assignment

The discount factor γ helps. With γ = 0.99, a reward at step 500 is worth
0.99^500 ≈ 0.007 to step 0. So recent actions get more credit than distant ones.
GAE (from Topic 1) refines this further.

### Structural credit assignment

If the observation has 83 features and the action has 3 components, which
feature-action combinations matter? The neural network learns this through
gradient descent, but it takes many episodes.

**Why this matters for supervision**: If the agent isn't learning, the problem
is often credit assignment. Possible fixes:
- Denser reward (easier to assign credit)
- Shorter episodes (less temporal distance between action and reward)
- Better observations (make relevant features more prominent)

---

## Level 3: Reward Scaling

The magnitude of rewards affects training stability.

### Problem: Unscaled rewards

```python
# BAD: huge range
kill = +100.0
death = -50.0
# The value network must predict values in [-5000, +10000]
# Gradients can explode
```

```python
# GOOD: moderate range
kill = +1.0
death = -0.5
# Value predictions in [-30, +60] for a 60-second episode
# Stable gradients
```

### Rule of thumb

Keep individual rewards in [-1, 1]. If you need differentiation (a kill is
"more important" than a death), use ratios: kill is 2x the magnitude of death
(|1.0| vs |-0.5|), not 100x.

---

## Level 4: Reward Hacking — The Biggest Risk

Agents optimize EXACTLY what you measure. Classic examples:

### Example 1: The coast-hugging boat
- **Intended**: boat races around a track
- **Reward**: +1 for each checkpoint passed
- **Result**: agent discovers it can drive in circles hitting the same 3
  checkpoints forever, scoring more than finishing the race

### Example 2: The suicidal soccer player
- **Intended**: score goals
- **Reward**: +1 for touching the ball (meant to encourage engagement)
- **Result**: agent vibrates on top of the ball, scoring infinite "touches"
  without ever kicking it toward the goal

### Example 3: Potential arena fighter hacks

Reward design we need to watch for:

| Reward | Potential exploit |
|--------|-------------------|
| +0.01 per step alive | Agent hides in corners, never engages |
| +0.1 for closeness to enemy | Agent bumps into enemies without shooting |
| -0.01 per step (time penalty) | Agent kamikazes immediately to end episode |
| +1.0 per kill only | Agent spawn-camps weak opponents only |

Our design mitigates these:
- No per-step survival bonus → no hiding incentive
- Kill reward is dominant → must actually score
- Death penalty is moderate → discourages suicide but doesn't cause excessive caution
- Shaping rewards are tiny → can't be exploited profitably

---

## Level 5: Potential-Based Reward Shaping (Theory)

There's a mathematically principled way to add shaping rewards WITHOUT changing
the optimal policy. It's called **potential-based reward shaping** (Ng et al., 1999):

```
F(s, s') = γ × Φ(s') - Φ(s)
```

Where Φ(s) is a "potential function" — a number representing how "good" a state
is. The shaped reward is added to the real reward.

**Intuition**: This rewards the agent for moving to higher-potential states and
penalizes moving to lower-potential states, but the total shaping reward over
a full episode telescopes to zero, so it doesn't change what's optimal long-term.

**Example for arena fighter**:
```python
def potential(state):
    # Higher potential when closer to nearest opponent
    return -distance_to_nearest_opponent / arena_diagonal

# Shaping reward at each step
F = 0.99 * potential(next_state) - potential(current_state)
```

This mathematically guarantees that adding F to the reward doesn't change the
optimal policy — it only speeds up learning by providing denser signal.

---

## Level 6: Reward Design Process

### Step 1: Define the primary objective
"Win the round" → proxy: "get more kills than deaths"

### Step 2: Assign sparse rewards to key events
```
+1.0 per kill (score increased)
-0.5 per death (death count increased)
```

### Step 3: Identify learning bottlenecks
Run training with sparse-only rewards. If the agent:
- Never engages → needs closeness shaping
- Fires randomly → needs accuracy shaping
- Learns fine → skip shaping entirely

### Step 4: Add minimal shaping (if needed)
Keep shaping rewards 10-100x smaller than sparse rewards. Monitor that the
agent doesn't get stuck optimizing the shaping signal.

### Step 5: Ablation
Train with and without each shaping term. If removing a shaping term doesn't
hurt final performance, remove it. Simpler is better.

---

## Level 7: Our rewards.py in Detail

```python
def compute_step_reward(
    prev_score: int,
    curr_score: int,
    prev_deaths: int,
    curr_deaths: int,
) -> float:
    """Primary reward from kill/death deltas."""
    kill_reward = 1.0 * (curr_score - prev_score)
    death_penalty = -0.5 * (curr_deaths - prev_deaths)
    return kill_reward + death_penalty
```

**Why +1.0 / -0.5 asymmetry?**
- We want the agent to be aggressive (kills matter more than deaths)
- A 1:1 ratio makes the agent overly cautious (a kill + death = net zero)
- 2:1 means trading kills 1-for-1 is still profitable

**What to watch for when supervising:**

1. **Average episode reward should increase** — most important metric
2. **Kill count should increase faster than death count** — agent is improving
3. **If reward plateaus near 0** — agent might be doing nothing; consider
   adding shaping rewards
4. **If reward is high but play looks degenerate** — reward hacking; review
   what behavior is actually being rewarded

---

## Sources

### Must-read
1. [Spinning Up: Reward](https://spinningup.openai.com/en/latest/spinningup/rl_intro.html#reward-and-return) — quick conceptual overview
2. [Reward Shaping in RL (blog)](https://gibberblot.github.io/rl-notes/single-agent/reward-shaping.html) — practical guide with examples

### Deeper understanding
3. [Ng et al. 1999: Policy invariance under reward transformations](https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/NgHaradaRussell-shaping-ICML1999.pdf) — the math behind potential-based shaping
4. [Specification gaming examples](https://docs.google.com/spreadsheets/d/e/2PACX-1vRPiprOaC3HsCf5Tuum8bRfzYUiKLRqJCOYV_GBcnGY2P_jCNBnJAe9kgFJtCYazhKNbxJIbEPo5e7b/pubhtml) — DeepMind's list of reward hacking examples (entertaining and educational)
5. [OpenAI: Faulty Reward Functions](https://openai.com/research/faulty-reward-functions) — real examples of reward hacking in practice
