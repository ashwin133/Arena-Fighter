"""
Action Mapping — From neural network output to game controls.

Demonstrates:
1. How raw network outputs are mapped to game actions
2. Deterministic (evaluation) vs stochastic (training) action selection
3. How log_prob is computed for PPO

Run: python 02_action_mapping.py
"""

import torch
import torch.nn as nn
from torch.distributions import Normal, Bernoulli
import numpy as np


class SimplePolicyHead(nn.Module):
    """
    Output layer of the policy network for our arena fighter.

    Takes features from the trunk and produces:
    - move_mean (2): mean of Gaussian for (move_x, move_y)
    - move_log_std (2): learned log standard deviation
    - fire_logit (1): logit for fire probability
    """

    def __init__(self, feature_dim: int = 128):
        super().__init__()
        self.move_head = nn.Linear(feature_dim, 2)
        self.move_log_std = nn.Parameter(torch.zeros(2))  # Learned!
        self.fire_head = nn.Linear(feature_dim, 1)

    def forward(self, features: torch.Tensor):
        move_mean = torch.tanh(self.move_head(features))   # [-1, 1]
        move_std = torch.exp(self.move_log_std)             # Always positive
        fire_prob = torch.sigmoid(self.fire_head(features)) # [0, 1]
        return move_mean, move_std, fire_prob


def demo_action_selection():
    print("=" * 60)
    print("ACTION MAPPING DEMO")
    print("=" * 60)

    head = SimplePolicyHead(feature_dim=128)

    # Simulate trunk output (normally this comes from the observation)
    features = torch.randn(128)

    # Forward pass
    move_mean, move_std, fire_prob = head(features)

    print("\n--- Raw network outputs ---")
    print(f"  move_mean:  [{move_mean[0].item():.4f}, {move_mean[1].item():.4f}]")
    print(f"  move_std:   [{move_std[0].item():.4f}, {move_std[1].item():.4f}]")
    print(f"  fire_prob:  {fire_prob.item():.4f}")

    # --- Evaluation mode (deterministic) ---
    print("\n--- Evaluation mode (deterministic) ---")
    eval_move_x = move_mean[0].item()
    eval_move_y = move_mean[1].item()
    eval_fire = fire_prob.item() > 0.5
    print(f"  move_x: {eval_move_x:+.4f}  (just use the mean)")
    print(f"  move_y: {eval_move_y:+.4f}")
    print(f"  fire:   {eval_fire}  (threshold at 0.5)")
    print("  → Same observation always produces the same action")

    # --- Training mode (stochastic) ---
    print("\n--- Training mode (stochastic) ---")
    print("  Sampling 5 actions from the same observation:\n")

    for i in range(5):
        # Movement: sample from Gaussian
        move_dist = Normal(move_mean, move_std)
        sampled_move = move_dist.sample()
        move_log_prob = move_dist.log_prob(sampled_move).sum()

        # Fire: sample from Bernoulli
        fire_dist = Bernoulli(fire_prob)
        sampled_fire = fire_dist.sample()
        fire_log_prob = fire_dist.log_prob(sampled_fire)

        total_log_prob = move_log_prob + fire_log_prob

        print(
            f"  Sample {i+1}: "
            f"move=({sampled_move[0].item():+.3f}, {sampled_move[1].item():+.3f}), "
            f"fire={'FIRE' if sampled_fire.item() == 1 else 'hold':4s}, "
            f"log_prob={total_log_prob.item():+.4f}"
        )

    print()
    print("  Notice: each sample is DIFFERENT even from the same observation.")
    print("  This is exploration — trying different actions to find better ones.")

    # --- How log_prob works for PPO ---
    print("\n--- log_prob and PPO ---")
    print()
    print("  PPO needs log_prob to compute the importance sampling ratio:")
    print("  ratio = exp(new_log_prob - old_log_prob)")
    print()
    print("  If ratio > 1: new policy makes this action MORE likely")
    print("  If ratio < 1: new policy makes this action LESS likely")
    print("  PPO clips ratio to [0.8, 1.2] to prevent too-large changes")

    # Demonstrate the ratio computation
    # Simulate: old policy had a certain log_prob, new policy has a different one
    old_log_prob = -1.5
    new_log_prob = -1.2  # Action is more likely under new policy

    ratio = np.exp(new_log_prob - old_log_prob)
    clipped = np.clip(ratio, 0.8, 1.2)

    print(f"\n  Example:")
    print(f"    old_log_prob = {old_log_prob:.2f}")
    print(f"    new_log_prob = {new_log_prob:.2f}")
    print(f"    ratio = exp({new_log_prob:.2f} - ({old_log_prob:.2f})) = {ratio:.4f}")
    print(f"    clipped = clip({ratio:.4f}, 0.8, 1.2) = {clipped:.4f}")
    print(f"    → This action is {ratio:.1%} as likely under the new policy")

    # --- Action to game controls ---
    print("\n--- Mapping to game controls ---")
    print()
    print("  Network output     →  BotControlOutput     →  Player state")
    print("  ─────────────────     ─────────────────        ────────────")
    print("  move_x (tanh)      →  .move_x              →  player.accel_x")
    print("  move_y (tanh)      →  .move_y              →  player.accel_y")
    print("  fire_prob > 0.5    →  .fire                →  player.fire_pressed")
    print()
    print("  The game server then applies movement physics (speed cap, friction)")
    print("  and fires a projectile if fire_pressed and cooldown allows it.")


if __name__ == "__main__":
    demo_action_selection()
