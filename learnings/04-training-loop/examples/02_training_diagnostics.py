"""
Training Diagnostics — What to monitor and what it means.

Runs a PPO training loop on CartPole and prints diagnostic metrics
at each episode, explaining what each metric means and what
healthy/unhealthy values look like.

Run: python 02_training_diagnostics.py
Expected: demonstrates healthy training metrics over ~200 episodes
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
import gymnasium as gym
import numpy as np
from collections import deque


class DiagnosticPPO:
    """PPO that tracks and reports diagnostic metrics."""

    def __init__(self, obs_dim, act_dim):
        self.gamma = 0.99
        self.clip_epsilon = 0.2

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

    def learn(self) -> dict:
        """Returns detailed diagnostic metrics."""
        obs, actions, rewards, dones, old_lps, values = zip(*self.buffer)
        obs = torch.FloatTensor(np.array(obs))
        actions = torch.LongTensor(actions)
        old_lps = torch.FloatTensor(old_lps)
        rewards = np.array(rewards, dtype=np.float32)
        dones = np.array(dones)
        values = np.array(values, dtype=np.float32)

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

        # Track metrics across epochs
        all_policy_losses = []
        all_value_losses = []
        all_entropies = []
        all_clip_fractions = []
        all_approx_kl = []

        for _ in range(4):
            probs = self.policy(obs)
            dist = Categorical(probs)
            new_lps = dist.log_prob(actions)
            new_vals = self.value(obs).squeeze()
            entropy = dist.entropy().mean()

            # PPO ratio and clipping
            ratio = torch.exp(new_lps - old_lps)

            # Diagnostic: what fraction of samples hit the clip?
            clip_fraction = (
                (ratio - 1.0).abs() > self.clip_epsilon
            ).float().mean()

            # Diagnostic: approximate KL divergence
            approx_kl = (old_lps - new_lps).mean()

            surr1 = ratio * advantages
            surr2 = torch.clamp(ratio, 0.8, 1.2) * advantages
            policy_loss = -torch.min(surr1, surr2).mean()
            value_loss = ((new_vals - returns) ** 2).mean()

            loss = policy_loss + 0.5 * value_loss - 0.01 * entropy
            self.optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(
                list(self.policy.parameters()) + list(self.value.parameters()),
                max_norm=0.5,
            )
            self.optimizer.step()

            all_policy_losses.append(policy_loss.item())
            all_value_losses.append(value_loss.item())
            all_entropies.append(entropy.item())
            all_clip_fractions.append(clip_fraction.item())
            all_approx_kl.append(approx_kl.item())

        self.buffer.clear()

        return {
            "policy_loss": np.mean(all_policy_losses),
            "value_loss": np.mean(all_value_losses),
            "entropy": np.mean(all_entropies),
            "clip_fraction": np.mean(all_clip_fractions),
            "approx_kl": np.mean(all_approx_kl),
        }


def main():
    env = gym.make("CartPole-v1")
    agent = DiagnosticPPO(
        obs_dim=env.observation_space.shape[0],
        act_dim=env.action_space.n,
    )

    reward_window = deque(maxlen=20)

    print("=" * 80)
    print("TRAINING DIAGNOSTICS")
    print("=" * 80)
    print()
    print("Metrics explained:")
    print("  Reward     — total reward this episode (higher = better)")
    print("  Avg(20)    — moving average reward (smooths out noise)")
    print("  PL         — policy loss (should be small and stable)")
    print("  VL         — value loss (should decrease over time)")
    print("  Entropy    — action randomness (should decrease slowly)")
    print("  Clip%      — fraction of samples clipped (target: 10-30%)")
    print("  KL         — policy change magnitude (target: < 0.05)")
    print()
    print(f"{'Ep':>4} {'Reward':>7} {'Avg(20)':>8} {'PL':>8} {'VL':>8} "
          f"{'Entropy':>8} {'Clip%':>6} {'KL':>7}  Status")
    print("─" * 80)

    for episode in range(300):
        obs, _ = env.reset()
        done = False
        ep_reward = 0.0

        while not done:
            action, lp, val = agent.act(obs)
            next_obs, reward, terminated, truncated, _ = env.step(action)
            done = terminated or truncated
            agent.store(obs, action, reward, done, lp, val)
            obs = next_obs
            ep_reward += reward

        metrics = agent.learn()
        reward_window.append(ep_reward)
        avg_reward = np.mean(reward_window)

        # Diagnose health
        status = ""
        if metrics["entropy"] < 0.05:
            status = "⚠ Entropy collapsed!"
        elif metrics["clip_fraction"] > 0.5:
            status = "⚠ Too much clipping"
        elif abs(metrics["approx_kl"]) > 0.1:
            status = "⚠ KL too high"
        elif avg_reward > 400:
            status = "✓ Solved!"
        elif avg_reward > 200:
            status = "↑ Learning well"

        if episode % 10 == 0 or status:
            print(
                f"{episode:4d} "
                f"{ep_reward:7.0f} "
                f"{avg_reward:8.1f} "
                f"{metrics['policy_loss']:8.4f} "
                f"{metrics['value_loss']:8.2f} "
                f"{metrics['entropy']:8.4f} "
                f"{metrics['clip_fraction']:5.1%} "
                f"{metrics['approx_kl']:+7.4f}"
                f"  {status}"
            )

    env.close()

    print()
    print("─" * 80)
    print("INTERPRETING THESE METRICS FOR ARENA FIGHTER:")
    print()
    print("  1. Reward: Should increase from negative (dying a lot) to positive")
    print("     (getting kills). Expect slower progress than CartPole because")
    print("     our environment is more complex.")
    print()
    print("  2. Policy loss: Spikes are OK occasionally. Persistent large values")
    print("     or NaN means the learning rate is too high.")
    print()
    print("  3. Value loss: Should generally trend down. If it stays high, the")
    print("     value network can't predict future rewards — possibly because")
    print("     the environment is too stochastic or observations are insufficient.")
    print()
    print("  4. Entropy: CartPole has 2 actions, so max entropy ≈ 0.69.")
    print("     Our arena has continuous actions, so entropy values will differ.")
    print("     Watch the TREND, not the absolute value.")
    print()
    print("  5. Clip fraction: 10-30% means the clipping is active but not")
    print("     dominating. If 0%, epsilon is too large (or LR too small).")
    print("     If >50%, the policy is changing too fast (reduce LR).")


if __name__ == "__main__":
    main()
