# Topic 5: Neural Networks (Policy and Value Networks)

## First Principles: What is a Neural Network?

A neural network is a **function** that maps inputs to outputs through layers
of simple math operations. Every "smart" behavior of the RL agent comes from
this function — there's no magic, just matrix multiplication and nonlinearities.

```
input (83 numbers) → [layer 1] → [layer 2] → output (3 numbers)
```

The network has **parameters** (weights and biases) that start random and get
adjusted during training to produce useful outputs.

---

## Level 1: A Single Neuron

The simplest unit. Takes N inputs, produces 1 output:

```
output = activation(w₁x₁ + w₂x₂ + ... + wₙxₙ + bias)
```

- **Weights** (w₁...wₙ): how much each input matters (learned)
- **Bias**: an offset (learned)
- **Activation**: a nonlinear function applied to the sum

Without activation, stacking layers is pointless — a chain of linear transforms
is still linear. Activations add the nonlinearity that lets networks learn
complex patterns.

### Common Activations

```
ReLU(x)    = max(0, x)          # Most common hidden layer activation
                                 # Simple, fast, works well

tanh(x)    = (eˣ - e⁻ˣ)/(eˣ + e⁻ˣ)  # Output range: [-1, 1]
                                       # Used for movement actions

sigmoid(x) = 1 / (1 + e⁻ˣ)     # Output range: [0, 1]
                                 # Used for fire probability
```

---

## Level 2: Layers and MLPs

A **layer** is a group of neurons that all take the same inputs:

```
Input (83 values)
    │
    ▼
Layer 1: 128 neurons, each takes all 83 inputs → 128 outputs
    │    activation: ReLU
    ▼
Layer 2: 128 neurons, each takes all 128 outputs from layer 1 → 128 outputs
    │    activation: ReLU
    ▼
Output: 3 neurons, each takes all 128 outputs from layer 2 → 3 outputs
         activation: tanh/sigmoid (depends on output type)
```

This is a **Multi-Layer Perceptron (MLP)** — the simplest useful network type.
"Fully connected" means every neuron connects to every neuron in the next layer.

### Parameter count

```
Layer 1: 83 inputs × 128 neurons + 128 biases = 10,752 parameters
Layer 2: 128 inputs × 128 neurons + 128 biases = 16,512 parameters
Output:  128 inputs × 3 neurons + 3 biases = 387 parameters
Total: ~27,600 parameters
```

28k parameters is tiny by modern standards (GPT-4 has trillions). This network
trains in minutes, not days. For our structured observation (83 features), an
MLP is sufficient — we don't need CNNs (for images) or RNNs (for sequences).
A future iteration could use a CNN on a spatial grid for richer projectile
awareness, but the vector approach is the right starting point.

---

## Level 3: Forward Pass

The **forward pass** computes the output from an input:

```python
import torch
import torch.nn as nn

class SimpleMLP(nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),   # Layer 1
            nn.ReLU(),                          # Activation
            nn.Linear(hidden_dim, hidden_dim),  # Layer 2
            nn.ReLU(),                          # Activation
            nn.Linear(hidden_dim, output_dim),  # Output layer
        )

    def forward(self, x):
        return self.net(x)

# Usage
model = SimpleMLP(input_dim=83, hidden_dim=128, output_dim=3)
obs = torch.randn(83)          # Random observation
output = model(obs)             # Forward pass → 3 numbers
```

`nn.Linear(in, out)` is a fully connected layer: `output = input @ weights.T + bias`
`nn.ReLU()` applies ReLU element-wise.

---

## Level 4: Backward Pass (Training)

The **backward pass** computes how each parameter should change to reduce the
loss (error). This uses **backpropagation** — the chain rule of calculus applied
through the network.

You don't need to understand the math. PyTorch handles it automatically:

```python
# 1. Forward pass
output = model(obs)

# 2. Compute loss (how wrong was the output?)
loss = some_loss_function(output, target)

# 3. Backward pass (compute gradients)
loss.backward()  # PyTorch auto-computes ∂loss/∂weight for every weight

# 4. Update weights
optimizer.step()  # weights -= learning_rate * gradients

# 5. Clear gradients for next iteration
optimizer.zero_grad()
```

The **learning rate** controls step size. Too large → unstable (weights jump
around). Too small → slow (barely changes). 3e-4 (0.0003) is a good default.

---

## Level 5: Our Two Networks

### Policy Network (the "actor")

Maps observation → action distribution parameters.

```python
class PolicyNetwork(nn.Module):
    def __init__(self, obs_dim):
        super().__init__()
        # Shared trunk
        self.trunk = nn.Sequential(
            nn.Linear(obs_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
        )
        # Movement head: 2 outputs → tanh → mean of Gaussian
        self.move_head = nn.Linear(128, 2)
        # Learned standard deviation for movement
        self.move_log_std = nn.Parameter(torch.zeros(2))
        # Fire head: 1 output → sigmoid → Bernoulli probability
        self.fire_head = nn.Linear(128, 1)

    def forward(self, obs):
        features = self.trunk(obs)

        move_mean = torch.tanh(self.move_head(features))  # [-1, 1]
        move_std = torch.exp(self.move_log_std)            # always positive

        fire_prob = torch.sigmoid(self.fire_head(features))  # [0, 1]

        return move_mean, move_std, fire_prob
```

**Why separate heads?** Movement is continuous (Gaussian distribution) while
fire is binary (Bernoulli distribution). They need different output activations
and different log_prob computations.

**Why learned log_std?** The standard deviation of the movement Gaussian
controls exploration. Starting at 0 (meaning std = exp(0) = 1.0 = high
exploration), it gradually decreases as the agent becomes more confident.

### Value Network (the "critic")

Maps observation → single value (expected future reward from this state).

```python
class ValueNetwork(nn.Module):
    def __init__(self, obs_dim):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, 1),  # Single output: state value
        )

    def forward(self, obs):
        return self.net(obs)  # No activation — value can be any real number
```

**Why no output activation?** The value can be negative (expected to lose),
zero, or positive. tanh would clip it to [-1, 1], which is wrong.

### Actor-Critic Architecture

Using both networks together is called **actor-critic**:
- The **actor** (policy net) decides what to do
- The **critic** (value net) evaluates how good the current state is
- PPO uses the critic to compute advantages (A = Q - V)

```
Observation (83 floats)
    │
    ├──→ Policy Net ──→ action + log_prob     (what to do)
    │
    └──→ Value Net  ──→ value                  (how good is this state)
```

---

## Level 6: Sampling Actions During Training

During training, we don't just take the mean action — we SAMPLE to explore:

```python
def select_action(self, obs):
    obs_tensor = torch.FloatTensor(obs)

    # Forward pass
    move_mean, move_std, fire_prob = self.policy_net(obs_tensor)
    value = self.value_net(obs_tensor)

    # Sample movement from Gaussian
    move_dist = Normal(move_mean, move_std)
    move_action = move_dist.sample()          # Random sample near mean
    move_log_prob = move_dist.log_prob(move_action).sum()  # For PPO ratio

    # Sample fire from Bernoulli
    fire_dist = Bernoulli(fire_prob)
    fire_action = fire_dist.sample()          # 0 or 1
    fire_log_prob = fire_dist.log_prob(fire_action)

    # Combine
    action = torch.cat([move_action, fire_action])
    log_prob = move_log_prob + fire_log_prob  # Sum of independent log probs

    return action.numpy(), log_prob.item(), value.item()
```

**Why sample?** If we always take the mean, the agent never discovers
better actions. Sampling explores the action space. Over time, as std
decreases, sampling converges toward the mean (exploitation > exploration).

**Why log_prob?** PPO needs the probability of the chosen action under
the old policy to compute the importance sampling ratio.

---

## Level 7: Why These Design Choices?

### Why 128 hidden units?

- 64 might be too small for 83 inputs with complex interactions
- 256 would work but trains slower with little benefit for our problem
- 128 is a common default for small-to-medium observation spaces

### Why 2 hidden layers?

- 1 layer can't represent complex functions (like "if enemy close AND angle
  right AND not in corner THEN fire")
- 2 layers can approximate any continuous function (universal approximation)
- 3+ layers rarely helps for structured observations (diminishing returns)

### Why ReLU?

- Simpler than alternatives (tanh, GELU, etc.)
- Doesn't suffer from vanishing gradients (the "dead neuron" problem is
  minor with proper initialization)
- Fast to compute

### Why not share weights between policy and value?

Shared networks (one trunk, two heads) can work and reduce parameters. But
for our scale (~21k params per net), separate networks:
- Are simpler to implement and debug
- Don't have gradient interference (policy and value losses pulling trunk
  weights in different directions)
- Are what CleanRL and most reference implementations use

We note in the plan that shared architecture is an option for later.

---

## Level 8: Saving and Loading

PyTorch models are saved/loaded via state dictionaries:

```python
# Save
torch.save({
    'policy_state_dict': policy_net.state_dict(),
    'value_state_dict': value_net.state_dict(),
    'optimizer_state_dict': optimizer.state_dict(),
    'episode': episode,
}, path)

# Load
checkpoint = torch.load(path)
policy_net.load_state_dict(checkpoint['policy_state_dict'])
value_net.load_state_dict(checkpoint['value_state_dict'])
optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
```

We save the optimizer state too — it contains momentum terms that help training
resume smoothly. Without it, resuming training has a "cold start" effect.

### What to watch for when supervising

1. **Model file size**: ~250KB for our networks. If it's 50MB, something's wrong.
2. **Loading errors**: usually mean the architecture changed between save and load
   (different hidden size, different obs_dim, etc.). The fix is to retrain.
3. **Deterministic evaluation**: when deploying, use `model.eval()` and take the
   mean action (not sampled). This gives consistent behavior.

---

## Sources

### Must-read
1. [3Blue1Brown: Neural Networks](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi) — the best visual explanation of neural nets (4 videos, ~1 hour total)
2. [PyTorch 60-minute Blitz](https://pytorch.org/tutorials/beginner/deep_learning_60min_blitz.html) — hands-on PyTorch intro

### Deeper understanding
3. [PyTorch nn.Module documentation](https://pytorch.org/docs/stable/nn.html) — reference for all layer types
4. [CleanRL PPO implementation](https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/ppo.py) — see how policy/value nets are used in practice
