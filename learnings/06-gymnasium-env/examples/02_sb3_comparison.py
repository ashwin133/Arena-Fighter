"""
SB3 Comparison — Custom PPO vs Stable Baselines 3.

Shows the same CartPole task solved two ways:
1. Our custom PPO loop (like what we build for arena fighter)
2. SB3's PPO (what we migrate to later — 5 lines of code)

This demonstrates WHY the Gymnasium API matters: same env, swap the algorithm.

Run: python 02_sb3_comparison.py

Note: SB3 section requires: pip install stable-baselines3
      If not installed, it will print the code instead of running it.
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
import gymnasium as gym
import numpy as np
import time


# ---------------------------------------------------------------------------
# Method 1: Custom PPO (what we're building)
# ---------------------------------------------------------------------------

class CustomPPO:
    """Minimal custom PPO."""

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


def run_custom_ppo(num_episodes=200):
    """Run our custom PPO on CartPole."""
    env = gym.make("CartPole-v1")
    agent = CustomPPO(env.observation_space.shape[0], env.action_space.n)

    rewards = []
    start = time.time()

    for ep in range(num_episodes):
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
        agent.learn()
        rewards.append(ep_reward)

    elapsed = time.time() - start
    env.close()

    avg = np.mean(rewards[-50:])
    return avg, elapsed


# ---------------------------------------------------------------------------
# Method 2: SB3 PPO (what we migrate to)
# ---------------------------------------------------------------------------

def run_sb3_ppo(num_episodes=200):
    """Run SB3's PPO on CartPole."""
    try:
        from stable_baselines3 import PPO as SB3PPO
    except ImportError:
        return None, None

    env = gym.make("CartPole-v1")
    start = time.time()

    # THIS IS IT. Five lines.
    model = SB3PPO("MlpPolicy", env, verbose=0, learning_rate=3e-4)
    model.learn(total_timesteps=num_episodes * 500)  # ~500 steps per episode

    # Evaluate
    rewards = []
    for _ in range(50):
        obs, _ = env.reset()
        done = False
        ep_reward = 0.0
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, _ = env.step(action)
            done = terminated or truncated
            ep_reward += reward
        rewards.append(ep_reward)

    elapsed = time.time() - start
    env.close()

    avg = np.mean(rewards)
    return avg, elapsed


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print("CUSTOM PPO vs STABLE BASELINES 3")
    print("=" * 60)
    print()

    # Run custom PPO
    print("Training with CUSTOM PPO (our implementation)...")
    custom_avg, custom_time = run_custom_ppo(200)
    print(f"  Average reward (last 50 eps): {custom_avg:.1f}")
    print(f"  Training time: {custom_time:.1f}s")
    print()

    # Run SB3 PPO
    print("Training with SB3 PPO...")
    sb3_avg, sb3_time = run_sb3_ppo(200)
    if sb3_avg is not None:
        print(f"  Average reward (last 50 eps): {sb3_avg:.1f}")
        print(f"  Training time: {sb3_time:.1f}s")
    else:
        print("  (stable-baselines3 not installed — showing code instead)")
        print()
        print("  from stable_baselines3 import PPO")
        print('  env = gym.make("CartPole-v1")')
        print('  model = PPO("MlpPolicy", env, verbose=1)')
        print("  model.learn(total_timesteps=100_000)")
        print('  model.save("cartpole_ppo")')
        print()
        print("  That's it. 5 lines. Same algorithm, same result.")

    print()
    print("=" * 60)
    print("WHY BUILD CUSTOM FIRST, THEN MIGRATE?")
    print("=" * 60)
    print()
    print("Custom PPO pros:")
    print("  + We understand every line of code")
    print("  + Easy to debug and modify")
    print("  + No dependency on SB3")
    print("  + Educational value")
    print()
    print("Custom PPO cons:")
    print("  - Missing optimizations (vectorized envs, GPU, etc.)")
    print("  - We might have subtle bugs")
    print("  - More code to maintain")
    print()
    print("SB3 PPO pros:")
    print("  + Battle-tested, optimized code")
    print("  + Built-in logging, callbacks, evaluation")
    print("  + Vectorized environments out of the box")
    print("  + 5 lines instead of 200")
    print()
    print("Our plan: build custom to learn, then wrap runner in Gymnasium")
    print("Env and switch to SB3 when we want performance.")
    print()
    print("The Gymnasium API is the bridge that makes this swap possible.")


if __name__ == "__main__":
    main()
