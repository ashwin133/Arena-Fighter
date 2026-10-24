"""
REINFORCE — The simplest policy gradient algorithm.

This trains an agent to balance a pole on a cart (CartPole).
REINFORCE is the foundation that PPO builds upon.

Key ideas demonstrated:
1. Policy is a neural network: observation → action probabilities
2. Collect a full episode of (state, action, reward)
3. Multiply log_prob of each action by the return (total future reward)
4. Gradient ascent: make high-reward actions more likely

Run: python 01_policy_gradient_basics.py
Expected: reward increases from ~20 to ~200+ over ~1000 episodes
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
import gymnasium as gym
import numpy as np


class PolicyNetwork(nn.Module):
    """Simple 2-layer MLP that outputs action probabilities."""

    def __init__(self, obs_dim: int, action_dim: int, hidden_dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim),
            nn.Softmax(dim=-1),  # Output probabilities that sum to 1
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def compute_returns(rewards: list[float], gamma: float = 0.99) -> list[float]:
    """
    Compute discounted returns for each timestep.

    G_t = r_t + γr_{t+1} + γ²r_{t+2} + ...

    We compute this backwards for efficiency:
    G_T = r_T
    G_{T-1} = r_{T-1} + γ * G_T
    G_{T-2} = r_{T-2} + γ * G_{T-1}
    ...
    """
    returns = []
    G = 0.0
    for r in reversed(rewards):
        G = r + gamma * G
        returns.insert(0, G)
    return returns


def train_reinforce():
    # Setup
    env = gym.make("CartPole-v1")
    obs_dim = env.observation_space.shape[0]  # 4 for CartPole
    action_dim = env.action_space.n           # 2 (left or right)

    policy = PolicyNetwork(obs_dim, action_dim)
    optimizer = optim.Adam(policy.parameters(), lr=1e-3)

    # Training loop
    for episode in range(1000):
        # --- Collect one episode ---
        obs, _ = env.reset()
        log_probs = []
        rewards = []
        done = False

        while not done:
            # Forward pass: get action probabilities
            obs_tensor = torch.FloatTensor(obs)
            probs = policy(obs_tensor)

            # Sample an action from the distribution
            dist = Categorical(probs)
            action = dist.sample()
            log_prob = dist.log_prob(action)  # log π(a|s) — needed for gradient

            # Take the action
            obs, reward, terminated, truncated, _ = env.step(action.item())
            done = terminated or truncated

            log_probs.append(log_prob)
            rewards.append(reward)

        # --- Learn from the episode ---
        returns = compute_returns(rewards)
        returns_tensor = torch.FloatTensor(returns)

        # Normalize returns (reduces variance significantly)
        if len(returns_tensor) > 1:
            returns_tensor = (returns_tensor - returns_tensor.mean()) / (
                returns_tensor.std() + 1e-8
            )

        # Policy gradient: -log_prob * return (negative because we minimize loss)
        loss = torch.tensor(0.0)
        for log_prob, G in zip(log_probs, returns_tensor):
            loss += -log_prob * G

        # Update the policy
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        # Log progress
        episode_reward = sum(rewards)
        if episode % 50 == 0:
            print(
                f"Episode {episode:4d} | "
                f"Reward: {episode_reward:6.1f} | "
                f"Loss: {loss.item():8.3f}"
            )

    env.close()
    print("\nDone! The agent should be scoring ~200+ (max for CartPole).")


if __name__ == "__main__":
    train_reinforce()
