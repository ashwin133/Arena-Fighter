"""
Training a Neural Network — Loss, gradients, and optimization.

Demonstrates the training process on a simple supervised learning task
(learning the XOR function), so you can see how weights change.

Then shows how this same process works inside PPO.

Run: python 02_training_a_network.py
"""

import torch
import torch.nn as nn
import torch.optim as optim


def train_xor():
    """
    Train a network to learn XOR — the simplest nonlinear function.

    XOR truth table:
      (0,0) → 0
      (0,1) → 1
      (1,0) → 1
      (1,1) → 0

    A single layer CAN'T learn this (it's not linearly separable).
    Two layers CAN — this is why we need hidden layers.
    """
    print("=" * 60)
    print("TRAINING A NETWORK TO LEARN XOR")
    print("=" * 60)
    print()

    # Data
    X = torch.FloatTensor([[0, 0], [0, 1], [1, 0], [1, 1]])
    Y = torch.FloatTensor([[0], [1], [1], [0]])

    # Network: 2 → 8 → 1
    model = nn.Sequential(
        nn.Linear(2, 8),
        nn.ReLU(),
        nn.Linear(8, 1),
        nn.Sigmoid(),
    )

    optimizer = optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.BCELoss()  # Binary Cross Entropy

    print("Training...")
    print(f"{'Epoch':>6} {'Loss':>8} {'Predictions':>30}")
    print("─" * 50)

    for epoch in range(1001):
        # 1. Forward pass
        predictions = model(X)

        # 2. Compute loss (how wrong are we?)
        loss = loss_fn(predictions, Y)

        # 3. Backward pass (compute gradients)
        optimizer.zero_grad()
        loss.backward()

        # 4. Update weights
        optimizer.step()

        if epoch % 100 == 0:
            preds = predictions.detach().numpy().flatten()
            print(
                f"{epoch:6d} "
                f"{loss.item():8.4f} "
                f"[{preds[0]:.3f}, {preds[1]:.3f}, {preds[2]:.3f}, {preds[3]:.3f}]"
                f"  (target: [0, 1, 1, 0])"
            )

    print()
    print("The network learned XOR through gradient descent!")
    print("Each step: loss told us HOW WRONG we were,")
    print("gradients told us WHICH DIRECTION to adjust,")
    print("and the optimizer made the adjustment.")


def show_ppo_training_analogy():
    """Show how the same process works in PPO."""
    print()
    print("=" * 60)
    print("HOW THIS MAPS TO PPO")
    print("=" * 60)
    print()

    print("Supervised learning (XOR above):")
    print("  1. Forward: prediction = model(input)")
    print("  2. Loss:    loss = how_wrong(prediction, correct_answer)")
    print("  3. Backward: loss.backward()  →  compute gradients")
    print("  4. Update:  optimizer.step()  →  adjust weights")
    print()
    print("PPO (our arena fighter):")
    print("  1. Forward: action_probs = policy(observation)")
    print("             value = value_net(observation)")
    print()
    print("  2. Loss (three components):")
    print("     a. Policy loss = -min(ratio × advantage, clipped × advantage)")
    print("        → 'Make good actions more likely, bad actions less likely'")
    print("        → The 'correct answer' comes from the advantage, not a label")
    print()
    print("     b. Value loss = (predicted_value - actual_return)²")
    print("        → 'Get better at predicting future reward'")
    print("        → This IS supervised: the 'label' is the computed return")
    print()
    print("     c. Entropy bonus = -entropy(action_probs)")
    print("        → 'Don't be too certain too quickly'")
    print("        → Encourages exploration")
    print()
    print("     Total = policy_loss + 0.5 × value_loss - 0.01 × entropy")
    print()
    print("  3. Backward: total_loss.backward()  →  gradients for ALL weights")
    print()
    print("  4. Update: optimizer.step()  →  adjust weights")
    print("             + gradient clipping (max_norm=0.5) for stability")
    print()
    print("The key difference:")
    print("  Supervised: we KNOW the right answer (label)")
    print("  RL/PPO:     we ESTIMATE the right answer (advantage)")
    print("  This is why RL is harder and noisier than supervised learning.")


def show_gradient_clipping():
    """Demonstrate why gradient clipping matters."""
    print()
    print("=" * 60)
    print("GRADIENT CLIPPING")
    print("=" * 60)
    print()

    model = nn.Linear(4, 1)

    # Simulate a large loss that creates huge gradients
    x = torch.randn(4) * 100  # Very large input
    target = torch.tensor([0.0])
    loss = (model(x) - target) ** 2
    loss.backward()

    # Show gradients before clipping
    grad_norm_before = torch.nn.utils.clip_grad_norm_(
        model.parameters(), max_norm=float("inf")  # Just measure, don't clip
    )
    print(f"Gradient norm before clipping: {grad_norm_before:.1f}")
    print("(This is huge — the optimizer would make a massive, unstable update)")
    print()

    # Reset and clip
    model.zero_grad()
    loss = (model(x) - target) ** 2
    loss.backward()

    grad_norm_after = torch.nn.utils.clip_grad_norm_(
        model.parameters(), max_norm=0.5
    )
    print(f"Gradient norm after clipping (max_norm=0.5): "
          f"{sum(p.grad.norm() for p in model.parameters()):.4f}")
    print("(Now the update will be small and controlled)")
    print()
    print("Gradient clipping prevents 'exploding gradients' — a common issue")
    print("in RL where a single bad episode can produce enormous loss values.")
    print("Our PPO uses max_norm=0.5, which is a standard default.")


if __name__ == "__main__":
    train_xor()
    show_ppo_training_analogy()
    show_gradient_clipping()
