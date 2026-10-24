# Topic 2: Observation & Action Spaces

## First Principles: The Agent's Interface

An RL agent interacts with the world through two channels:

```
Observation (what it sees)  →  Agent brain  →  Action (what it does)
```

The **observation space** defines the shape and range of all possible
observations. The **action space** defines all possible actions. These are the
most important design decisions in applied RL — even a perfect algorithm fails
with bad observation or action design.

---

## Level 1: What is a "Space"?

A space is a formal description of valid values. Think of it as a type system
for RL:

```python
# A Box space: continuous values within bounds
obs_space = Box(low=-1.0, high=1.0, shape=(83,))
# → 83 floating point numbers, each between -1 and 1

# A Discrete space: one of N integers
action_space = Discrete(4)
# → one of {0, 1, 2, 3}  (e.g., up/down/left/right)

# A MultiBinary space: multiple binary flags
action_space = MultiBinary(3)
# → [0,1,1] or [1,0,0] etc.
```

For our arena fighter:
- **Observation**: `Box(shape=(83,))` — 83 continuous features (self + opponents + projectiles + global)
- **Action**: `Box(shape=(3,))` — 3 continuous outputs (move_x, move_y, fire_prob)

---

## Level 2: Observation Design Principles

### Principle 1: Include everything the agent needs to make good decisions

Ask yourself: "Could a human play well with ONLY this information?"

Our observation includes:
- Own position (x, y) — "where am I?"
- Own gun angle — "where am I aiming?"
- Each opponent's relative position (dx, dy) — "where are they relative to me?"
- Distance to each opponent — "how close?"
- Angle to each opponent — "which direction?"
- Each opponent's gun angle — "are they aiming at me?"
- Current game tick — "how much time is left?"
- Round phase — "is the round active?"

Missing information the agent CAN'T see:
- Its own health/lives — would matter if we add health (not currently in game)
- Opponent scores — could inform strategy (not critical)

### Principle 2: Normalize everything to roughly [-1, 1] or [0, 1]

Neural networks work best when inputs are in a similar range. If position is
0-2000 but angle is 0-6.28, the network has to learn very different weight
scales for each feature.

```python
# BAD: raw values
obs = [1500.0, 800.0, 3.14]  # x=1500, y=800, angle=3.14

# GOOD: normalized
obs = [0.75, 0.40, 0.50]     # x/2000, y/2000, angle/2π
```

### Principle 3: Use relative coordinates, not absolute

Absolute positions are harder to generalize from. If the agent learns "shoot
when enemy is at (500, 300)", it won't generalize to enemies at (1500, 1200).
Relative coordinates generalize naturally:

```python
# BAD: absolute opponent position
obs = [own_x, own_y, enemy_x, enemy_y]

# GOOD: relative to self
obs = [own_x_norm, own_y_norm, enemy_dx, enemy_dy, distance, angle]
```

### Principle 4: Fixed-size observations

Neural networks need fixed-size inputs. But the number of opponents varies!
Solution: **zero-padding**.

Define a max_opponents (e.g., 5). If only 3 opponents are alive, the last 2
opponent slots are all zeros. The network learns that zeros = "no opponent here".

```python
# max_opponents = 5, features per opponent = 5
# Only 2 opponents alive:
opponent_features = [
    0.3, -0.1, 0.5, 1.2, 0.8,   # opponent 1 (alive)
    -0.4, 0.2, 0.3, -0.5, 0.1,  # opponent 2 (alive)
    0.0, 0.0, 0.0, 0.0, 0.0,    # slot 3 (empty)
    0.0, 0.0, 0.0, 0.0, 0.0,    # slot 4 (empty)
    0.0, 0.0, 0.0, 0.0, 0.0,    # slot 5 (empty)
]
```

### Principle 5: Encode categorical data as one-hot

Round phase is one of 4 values (WAITING, ACTIVE, ROUND_END, COUNTDOWN). Don't
encode as a single number (0,1,2,3) because the network would think COUNTDOWN(3)
is "more" than WAITING(0).

```python
# BAD: ordinal encoding
phase = 2  # ROUND_END

# GOOD: one-hot encoding
phase = [0, 0, 1, 0]  # [WAITING, ACTIVE, ROUND_END, COUNTDOWN]
```

---

## Level 3: Our Arena Observation in Detail

```
Index   Feature                     Range       Notes
─────   ─────────────────────────   ─────────   ─────────────────
Self (3 features):
0       own_x (normalized)          [0, 1]      x / arena_width
1       own_y (normalized)          [0, 1]      y / arena_height
2       own_gun_angle (normalized)  [0, 1]      angle / 2π

Per opponent (5 features x 5 slots = 25):
3+5i    relative_dx                 [-1, 1]     dx / arena_diagonal
4+5i    relative_dy                 [-1, 1]     dy / arena_diagonal
5+5i    distance                    [0, 1]      dist / arena_diagonal
6+5i    angle_to_target             [0, 1]      angle / 2π
7+5i    opponent_gun_angle          [0, 1]      angle / 2π

Per projectile (5 features x 10 slots = 50):
28+5j   proj_rel_dx                 [-1, 1]     dx / arena_diagonal
29+5j   proj_rel_dy                 [-1, 1]     dy / arena_diagonal
30+5j   proj_vel_dx                 [-1, 1]     vx / max_projectile_speed
31+5j   proj_vel_dy                 [-1, 1]     vy / max_projectile_speed
32+5j   proj_present                {0, 1}      1.0 if slot occupied, 0.0 if padding

Sorted by distance to agent (nearest first). Empty slots zero-padded.
The velocity features (vel_dx, vel_dy) tell the agent which direction
the projectile is traveling — essential for predicting whether to dodge
left or right.

Global (5 features):
78      tick_normalized             [0, 1]      tick / max_ticks
79      phase_WAITING               {0, 1}      one-hot
80      phase_ACTIVE                {0, 1}      one-hot
81      phase_ROUND_END             {0, 1}      one-hot
82      phase_COUNTDOWN             {0, 1}      one-hot

Total: 83 features
```

The `BotWorldView` dataclass already provides most of this raw data. The
`ObservationBuilder` normalizes and packs it into a numpy array. Projectile
data comes from `RoomState.projectiles` during training, and will need to
be exposed via `BotWorldView` for live inference.

---

## Level 4: Action Space Design

### Discrete vs Continuous

**Discrete**: choose from a fixed set (up/down/left/right/fire/no-fire).
Simple but can't represent "move slightly left while firing".

**Continuous**: output real numbers. More expressive. Our game naturally has
continuous controls (joystick-like movement + fire trigger).

### Our Action Space

```python
action = [move_x, move_y, fire_prob]
#         tanh     tanh    sigmoid
#        [-1,1]   [-1,1]   [0,1]
```

The policy network outputs raw numbers. Activation functions constrain them:
- **tanh**: squashes to [-1, 1] — natural for directional movement
- **sigmoid**: squashes to [0, 1] — natural for probability

At inference time:
```python
move_x = tanh(network_output[0])    # -1 = full left, +1 = full right
move_y = tanh(network_output[1])    # -1 = full up, +1 = full down
fire = sigmoid(network_output[2]) > 0.5  # probability → boolean
```

### During Training: Stochastic Actions

During training, we DON'T use the mean directly. We sample from a distribution
to encourage exploration:

```python
# Movement: sample from Gaussian around the mean
move_mean = tanh(network_output[:2])       # [-1, 1]
move_std = exp(learned_log_std)             # always positive
move_action = Normal(move_mean, move_std).sample()

# Fire: sample from Bernoulli
fire_prob = sigmoid(network_output[2])
fire_action = Bernoulli(fire_prob).sample()  # 0 or 1
```

The `log_prob` of these samples is what PPO uses for its ratio computation.

---

## Level 5: Common Pitfalls

### Pitfall 1: Information leakage

Don't include information the agent shouldn't have:
- Other players' scores (if it should play the same regardless)
- Internal game state (like random seeds)

### Pitfall 2: Redundant features

Including both `(dx, dy)` AND `distance` is technically redundant (distance =
sqrt(dx² + dy²)). But it's fine — it makes it easier for the network to learn
distance-based behaviors without having to discover the sqrt relationship.

### Pitfall 3: Observation aliasing

Two different game states that produce the same observation. Example: if we
only included distance but not angle, the agent couldn't distinguish an enemy
to its left from one to its right. Our observation avoids this by including
both relative position (dx, dy) and angle.

### Pitfall 4: Overly large observations

More features ≠ better. Each feature adds parameters to the first layer and
noise the network must filter. Our 83-dim observation is moderate — the
projectile slots add necessary information for dodging, but we should monitor
whether the extra features slow down learning. If they do, consider reducing
K or switching to a spatial encoding (CNN) in a future iteration.

### Pitfall 5: Action range mismatch

If the environment expects actions in [0, 1] but the network outputs [-1, 1],
the agent can never reach half the action space. Always verify the mapping.

---

## Level 6: How This Connects to Our Plan

```
BotWorldView                    ObservationBuilder              numpy array
(game data types)    ──────>    (normalize + pack)    ──────>   (83 floats)
                                                                    │
                                                                    ▼
                                                               PPOAgent
                                                               (neural net)
                                                                    │
                                                                    ▼
numpy array                     BotControlOutput                action
(3 floats)           <──────    (move_x, move_y, fire)  <────  (mapped)
```

The `ObservationBuilder` is the bridge between game types and RL types.
The `BotControlOutput` is the bridge back.

### What to watch for when supervising

1. **Are all features populated?** Zero observations usually mean a bug in the
   builder, not "no data available".
2. **Are normalizations correct?** Print raw vs normalized values for sanity.
3. **Is the action mapping working?** The agent should move when move_x/y != 0.
   If it's stuck, check the mapping from network output to player accel.
4. **Observation dimensionality matches network input** — a mismatch here causes
   an immediate crash, so it's easy to catch.

---

## Sources

### Must-read
1. [Gymnasium Spaces documentation](https://gymnasium.farama.org/api/spaces/) — authoritative reference for space types
2. [Spinning Up: Observation and Action Spaces](https://spinningup.openai.com/en/latest/spinningup/rl_intro.html#key-concepts-and-terminology) — brief conceptual overview

### Deeper understanding
3. [Deep RL Course: Observation Design](https://huggingface.co/learn/deep-rl-course/) — HuggingFace course with practical examples
4. [Designing Observation and Action Spaces (blog)](https://towardsdatascience.com/a-guide-to-designing-effective-observation-and-action-spaces-for-reinforcement-learning-cc450c8e5464/) — practical design guide
