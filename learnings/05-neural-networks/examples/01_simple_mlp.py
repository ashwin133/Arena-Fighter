"""
Simple MLP — Understanding neural networks from scratch.

Builds a tiny neural network step by step, showing:
1. What a Linear layer actually computes (matrix multiply + bias)
2. What ReLU does visually
3. Forward pass with real numbers
4. How PyTorch automates all of this

Run: python 01_simple_mlp.py
"""

import torch
import torch.nn as nn
import numpy as np


def manual_forward_pass():
    """Do a forward pass manually with numpy to see what happens inside."""
    print("=" * 60)
    print("MANUAL FORWARD PASS (numpy)")
    print("=" * 60)
    print()

    # Input: a 4-dimensional observation (like CartPole)
    x = np.array([0.5, -0.3, 0.1, 0.8])
    print(f"Input (4 features): {x}")
    print()

    # Layer 1: 4 inputs → 3 neurons
    # Each neuron has 4 weights + 1 bias
    np.random.seed(42)
    W1 = np.random.randn(3, 4) * 0.5  # 3 neurons, each with 4 weights
    b1 = np.zeros(3)

    print("Layer 1 weights (3 neurons × 4 inputs):")
    for i in range(3):
        print(f"  Neuron {i}: weights={W1[i].round(3)}, bias={b1[i]:.3f}")
    print()

    # Linear transform: output = input @ weights.T + bias
    z1 = x @ W1.T + b1
    print(f"After linear transform (W1 @ x + b1): {z1.round(4)}")

    # ReLU activation: max(0, x)
    a1 = np.maximum(0, z1)
    print(f"After ReLU activation: {a1.round(4)}")
    print(f"  (Negative values become 0, positive values stay the same)")
    print()

    # Layer 2: 3 inputs → 2 outputs
    W2 = np.random.randn(2, 3) * 0.5
    b2 = np.zeros(2)

    z2 = a1 @ W2.T + b2
    print(f"Layer 2 output (before activation): {z2.round(4)}")

    # tanh activation for output (like movement)
    output = np.tanh(z2)
    print(f"After tanh activation: {output.round(4)}")
    print(f"  (Squashed to [-1, 1] — suitable for movement commands)")
    print()
    print("That's it! A neural network is just matrix multiplications")
    print("with nonlinear activations between them.")


def pytorch_equivalent():
    """Same thing, but using PyTorch (much cleaner)."""
    print()
    print("=" * 60)
    print("PYTORCH EQUIVALENT")
    print("=" * 60)
    print()

    # Define the network
    model = nn.Sequential(
        nn.Linear(4, 3),     # Layer 1: 4 → 3
        nn.ReLU(),           # Activation
        nn.Linear(3, 2),     # Layer 2: 3 → 2
        nn.Tanh(),           # Output activation
    )

    # Print parameter counts
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Network architecture: 4 → 3 (ReLU) → 2 (tanh)")
    print(f"Total parameters: {total_params}")
    print()

    for name, param in model.named_parameters():
        print(f"  {name}: shape={list(param.shape)}, "
              f"values={param.data.flatten()[:4].numpy().round(3)}...")
    print()

    # Forward pass
    x = torch.FloatTensor([0.5, -0.3, 0.1, 0.8])
    output = model(x)
    print(f"Input:  {x.numpy()}")
    print(f"Output: {output.detach().numpy().round(4)}")
    print()
    print("PyTorch handles all the matrix math and activation functions.")
    print("model(x) calls forward() automatically.")


def show_arena_networks():
    """Show our actual arena fighter network architecture."""
    print()
    print("=" * 60)
    print("ARENA FIGHTER NETWORKS")
    print("=" * 60)
    print()

    obs_dim = 83  # Our observation size (self + opponents + projectiles + global)

    # Policy network
    policy_trunk = nn.Sequential(
        nn.Linear(obs_dim, 128),
        nn.ReLU(),
        nn.Linear(128, 128),
        nn.ReLU(),
    )
    move_head = nn.Linear(128, 2)    # move_x, move_y means
    fire_head = nn.Linear(128, 1)    # fire probability logit

    # Value network
    value_net = nn.Sequential(
        nn.Linear(obs_dim, 128),
        nn.ReLU(),
        nn.Linear(128, 128),
        nn.ReLU(),
        nn.Linear(128, 1),
    )

    # Count parameters
    policy_params = (
        sum(p.numel() for p in policy_trunk.parameters())
        + sum(p.numel() for p in move_head.parameters())
        + sum(p.numel() for p in fire_head.parameters())
        + 2  # move_log_std (learned parameter)
    )
    value_params = sum(p.numel() for p in value_net.parameters())

    print("POLICY NETWORK (the actor — decides what to do):")
    print(f"  Input:  {obs_dim} features (observation)")
    print(f"  Trunk:  {obs_dim} → 128 (ReLU) → 128 (ReLU)")
    print(f"  Heads:  128 → 2 (tanh) = move_mean")
    print(f"          128 → 1 (sigmoid) = fire_prob")
    print(f"          + 2 learned params = move_log_std")
    print(f"  Parameters: {policy_params:,}")
    print()

    print("VALUE NETWORK (the critic — evaluates how good a state is):")
    print(f"  Input:  {obs_dim} features (observation)")
    print(f"  Layers: {obs_dim} → 128 (ReLU) → 128 (ReLU) → 1")
    print(f"  Output: single float (no activation — value can be any number)")
    print(f"  Parameters: {value_params:,}")
    print()

    print(f"TOTAL: {policy_params + value_params:,} parameters")
    print(f"  (For comparison: GPT-3 has 175 billion parameters)")
    print(f"  (Our networks are tiny — they train in minutes, not weeks)")
    print()

    # Demo forward pass
    obs = torch.randn(obs_dim)
    features = policy_trunk(obs)
    move_mean = torch.tanh(move_head(features))
    fire_prob = torch.sigmoid(fire_head(features))
    value = value_net(obs)

    print("Example forward pass:")
    print(f"  Observation:  {obs[:5].detach().numpy().round(3)}... ({obs_dim} values)")
    print(f"  Move mean:    ({move_mean[0].item():.4f}, {move_mean[1].item():.4f})")
    print(f"  Fire prob:    {fire_prob.item():.4f}")
    print(f"  State value:  {value.item():.4f}")


if __name__ == "__main__":
    manual_forward_pass()
    pytorch_equivalent()
    show_arena_networks()
