"""
Sparse vs Dense Rewards — Why density matters for learning speed.

This runs the same PPO agent on CartPole with two reward schemes:
1. Sparse: +1 only when episode reaches max length (500 steps)
2. Dense: +1 every step the pole is balanced (default CartPole)

You'll see that dense rewards learn MUCH faster.

Run: python 01_sparse_vs_dense.py
Expected: Dense learns in ~200 episodes, Sparse struggles even after 500
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
import gymnasium as gym
import numpy as np


class SimplePPO:
    """Minimal PPO (same as Topic 1 example, condensed)."""

    def __init__(self, obs_dim, act_dim):
        self.gamma = 0.99
        self.policy = nn.Sequential(
            nn.Linear(obs_dim, 64), nn.ReLU(),
            nn.Linear(64, 64), nn.ReLU(),
            nn.Linear(64, act_dim), nn.Softmax(dim=-1),
        )
        self.value = nn.Sequential(
            nn.Linear(obs_dim, 64), nn.ReLU(),
            nn.Linear(64, 64), nn.ReLU(),
            nn.Linear(64, 1),
        )
        self.optimizer = optim.Adam(
            list(self.policy.parameters()) + list(self.value.parameters()),
            lr=3e-4,
        )
        self.buffer = []

    def act(self, obs):
        with torch.no_grad():
            probs = self.policy(torch.FloatTensor(obs))
            val = self.value(torch.FloatTensor(obs))
        dist = Categorical(probs)
        action = dist.sample()
        return action.item(), dist.log_prob(action).item(), val.item()

    def store(self, obs, action, reward, done, log_prob, value):
        self.buffer.append((obs, action, reward, done, log_prob, value))

    def learn(self):
        if not self.buffer:
            return
        obs, actions, rewards, dones, old_lps, values = zip(*self.buffer)
        obs = torch.FloatTensor(np.array(obs))
        actions = torch.LongTensor(actions)
        old_lps = torch.FloatTensor(old_lps)
        rewards = np.array(rewards, dtype=np.float32)
        dones = np.array(dones)
        values = np.array(values, dtype=np.float32)

        # GAE
        T = len(rewards)
        advantages = np.zeros(T, dtype=np.float32)
        gae = 0.0
        for t in reversed(range(T)):
            nv = values[t + 1] if t + 1 < T else 0.0
            if dones[t]:
                nv = 0.0
                gae = 0.0
            delta = rewards[t] + self.gamma * nv - values[t]
            gae = delta + self.gamma * 0.95 * gae
            advantages[t] = gae

        returns = torch.FloatTensor(advantages + values)
        advantages = torch.FloatTensor(advantages)
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        for _ in range(4):
            probs = self.policy(obs)
            dist = Categorical(probs)
            new_lps = dist.log_prob(actions)
            new_vals = self.value(obs).squeeze()

            ratio = torch.exp(new_lps - old_lps)
            surr1 = ratio * advantages
            surr2 = torch.clamp(ratio, 0.8, 1.2) * advantages
            policy_loss = -torch.min(surr1, surr2).mean()
            value_loss = ((new_vals - returns) ** 2).mean()
            entropy = dist.entropy().mean()

            loss = policy_loss + 0.5 * value_loss - 0.01 * entropy
            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()

        self.buffer.clear()


def train_with_reward_type(reward_type: str, num_episodes: int = 500) -> list[float]:
    """Train PPO with either 'dense' or 'sparse' rewards."""
    env = gym.make("CartPole-v1")
    agent = SimplePPO(
        obs_dim=env.observation_space.shape[0],
        act_dim=env.action_space.n,
    )

    reward_history = []

    for episode in range(num_episodes):
        obs, _ = env.reset()
        done = False
        steps = 0
        actual_reward = 0.0

        while not done:
            action, log_prob, value = agent.act(obs)
            next_obs, reward, terminated, truncated, _ = env.step(action)
            done = terminated or truncated
            steps += 1

            # --- THE KEY DIFFERENCE ---
            if reward_type == "dense":
                # Default: +1 every step the pole is balanced
                shaped_reward = reward
            elif reward_type == "sparse":
                # Only reward at the end if we reached max steps
                if done and steps >= 500:
                    shaped_reward = 10.0  # Big reward for success
                else:
                    shaped_reward = 0.0   # No feedback otherwise
            else:
                raise ValueError(f"Unknown reward type: {reward_type}")

            agent.store(obs, action, shaped_reward, done, log_prob, value)
            obs = next_obs
            actual_reward += reward  # Track real performance regardless

        agent.learn()
        reward_history.append(actual_reward)

    env.close()
    return reward_history


def main():
    print("Training with DENSE rewards (default CartPole)...")
    dense_rewards = train_with_reward_type("dense", num_episodes=500)

    print("Training with SPARSE rewards (only at episode end)...")
    sparse_rewards = train_with_reward_type("sparse", num_episodes=500)

    # Print comparison
    print("\n" + "=" * 60)
    print("RESULTS: Sparse vs Dense Rewards")
    print("=" * 60)

    windows = [50, 100, 200, 500]
    for w in windows:
        if w <= len(dense_rewards):
            dense_avg = np.mean(dense_rewards[-w:])
            sparse_avg = np.mean(sparse_rewards[-w:])
            print(f"\n  Average reward (last {w} episodes):")
            print(f"    Dense:  {dense_avg:6.1f}")
            print(f"    Sparse: {sparse_avg:6.1f}")

    print("\n--- Takeaway ---")
    print("Dense rewards give the agent feedback EVERY step, so it learns fast.")
    print("Sparse rewards give feedback only at the end, so the agent has to")
    print("discover good behavior by chance — much slower learning.")
    print()
    print("For our arena fighter:")
    print("  +1 per kill is sparse (kills are rare at first)")
    print("  Optional shaping rewards (closeness, accuracy) make it denser")
    print("  Start with sparse-only; add shaping if learning is too slow")


if __name__ == "__main__":
    main()
