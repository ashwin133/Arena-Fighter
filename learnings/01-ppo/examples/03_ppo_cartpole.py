"""
Full PPO implementation on CartPole.

This is a complete, minimal PPO that you can read top-to-bottom.
It demonstrates every concept from the PPO explanation:
- Policy and value networks
- Action sampling with log_prob
- GAE advantage estimation
- Clipped surrogate objective
- Multiple epochs over the same rollout
- Entropy bonus

Run: python 03_ppo_cartpole.py
Expected: reward reaches ~500 (max) within ~300 episodes

This maps directly to our arena fighter's PPOAgent — same structure,
just different obs/action dimensions.
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
import gymnasium as gym
import numpy as np


# ---------------------------------------------------------------------------
# Networks
# ---------------------------------------------------------------------------

class PolicyNet(nn.Module):
    """Maps observation → action probabilities (discrete for CartPole)."""

    def __init__(self, obs_dim: int, act_dim: int, hidden: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, act_dim),
            nn.Softmax(dim=-1),
        )

    def forward(self, x):
        return self.net(x)


class ValueNet(nn.Module):
    """Maps observation → scalar value (expected future reward)."""

    def __init__(self, obs_dim: int, hidden: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, 1),
        )

    def forward(self, x):
        return self.net(x).squeeze(-1)


# ---------------------------------------------------------------------------
# PPO Agent
# ---------------------------------------------------------------------------

class PPOAgent:
    def __init__(
        self,
        obs_dim: int,
        act_dim: int,
        lr: float = 3e-4,
        gamma: float = 0.99,
        gae_lambda: float = 0.95,
        clip_epsilon: float = 0.2,
        epochs: int = 4,
        batch_size: int = 64,
        entropy_coef: float = 0.01,
        value_coef: float = 0.5,
    ):
        self.gamma = gamma
        self.gae_lambda = gae_lambda
        self.clip_epsilon = clip_epsilon
        self.epochs = epochs
        self.batch_size = batch_size
        self.entropy_coef = entropy_coef
        self.value_coef = value_coef

        self.policy = PolicyNet(obs_dim, act_dim)
        self.value = ValueNet(obs_dim)
        self.optimizer = optim.Adam(
            list(self.policy.parameters()) + list(self.value.parameters()),
            lr=lr,
        )

        # Transition buffer (cleared after each learn() call)
        self.obs_buf = []
        self.act_buf = []
        self.rew_buf = []
        self.done_buf = []
        self.logprob_buf = []
        self.val_buf = []

    def select_action(self, obs: np.ndarray) -> tuple[int, float, float]:
        """
        Sample an action from the policy.
        Returns: (action, log_prob, value)
        """
        obs_t = torch.FloatTensor(obs)

        with torch.no_grad():
            probs = self.policy(obs_t)
            value = self.value(obs_t)

        dist = Categorical(probs)
        action = dist.sample()
        log_prob = dist.log_prob(action)

        return action.item(), log_prob.item(), value.item()

    def store_transition(
        self,
        obs: np.ndarray,
        action: int,
        reward: float,
        done: bool,
        log_prob: float,
        value: float,
    ):
        """Store one transition in the buffer."""
        self.obs_buf.append(obs)
        self.act_buf.append(action)
        self.rew_buf.append(reward)
        self.done_buf.append(done)
        self.logprob_buf.append(log_prob)
        self.val_buf.append(value)

    def learn(self) -> dict:
        """
        Run PPO update on stored transitions. Returns loss metrics.

        This is the core of PPO:
        1. Compute GAE advantages
        2. For K epochs, update policy and value using clipped objective
        3. Clear buffer
        """
        # Convert buffers to tensors
        obs = torch.FloatTensor(np.array(self.obs_buf))
        actions = torch.LongTensor(self.act_buf)
        old_log_probs = torch.FloatTensor(self.logprob_buf)
        rewards = np.array(self.rew_buf)
        dones = np.array(self.done_buf)
        values = np.array(self.val_buf)

        # --- Step 1: Compute GAE advantages ---
        T = len(rewards)
        advantages = np.zeros(T)
        gae = 0.0

        for t in reversed(range(T)):
            if t == T - 1:
                next_value = 0.0  # Terminal
            else:
                next_value = values[t + 1]

            if dones[t]:
                next_value = 0.0
                gae = 0.0

            delta = rewards[t] + self.gamma * next_value - values[t]
            gae = delta + self.gamma * self.gae_lambda * gae
            advantages[t] = gae

        returns = advantages + values  # Targets for value network

        advantages = torch.FloatTensor(advantages)
        returns = torch.FloatTensor(returns)

        # Normalize advantages (important for stable training)
        if len(advantages) > 1:
            advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        # --- Step 2: PPO update for K epochs ---
        total_policy_loss = 0.0
        total_value_loss = 0.0
        total_entropy = 0.0
        num_updates = 0

        indices = np.arange(T)

        for _ in range(self.epochs):
            np.random.shuffle(indices)

            for start in range(0, T, self.batch_size):
                end = start + self.batch_size
                batch_idx = indices[start:end]

                # Get batch
                b_obs = obs[batch_idx]
                b_actions = actions[batch_idx]
                b_old_log_probs = old_log_probs[batch_idx]
                b_advantages = advantages[batch_idx]
                b_returns = returns[batch_idx]

                # Forward pass with CURRENT policy (may differ from old)
                probs = self.policy(b_obs)
                dist = Categorical(probs)
                new_log_probs = dist.log_prob(b_actions)
                entropy = dist.entropy().mean()

                new_values = self.value(b_obs)

                # --- THE PPO CLIPPING ---
                # Ratio: how much more/less likely is this action under new policy?
                ratio = torch.exp(new_log_probs - b_old_log_probs)

                # Unclipped objective
                surr1 = ratio * b_advantages

                # Clipped objective: ratio can't go below 0.8 or above 1.2
                clipped_ratio = torch.clamp(
                    ratio,
                    1.0 - self.clip_epsilon,
                    1.0 + self.clip_epsilon,
                )
                surr2 = clipped_ratio * b_advantages

                # Take the MINIMUM (pessimistic — prevents too-large updates)
                policy_loss = -torch.min(surr1, surr2).mean()

                # Value loss: MSE between predicted and actual returns
                value_loss = ((new_values - b_returns) ** 2).mean()

                # Total loss
                loss = (
                    policy_loss
                    + self.value_coef * value_loss
                    - self.entropy_coef * entropy  # Negative because we maximize entropy
                )

                # Backprop and update
                self.optimizer.zero_grad()
                loss.backward()
                # Gradient clipping (prevents exploding gradients)
                nn.utils.clip_grad_norm_(
                    list(self.policy.parameters()) + list(self.value.parameters()),
                    max_norm=0.5,
                )
                self.optimizer.step()

                total_policy_loss += policy_loss.item()
                total_value_loss += value_loss.item()
                total_entropy += entropy.item()
                num_updates += 1

        # --- Step 3: Clear buffer ---
        self.obs_buf.clear()
        self.act_buf.clear()
        self.rew_buf.clear()
        self.done_buf.clear()
        self.logprob_buf.clear()
        self.val_buf.clear()

        return {
            "policy_loss": total_policy_loss / max(num_updates, 1),
            "value_loss": total_value_loss / max(num_updates, 1),
            "entropy": total_entropy / max(num_updates, 1),
        }


# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

def main():
    env = gym.make("CartPole-v1")
    obs_dim = env.observation_space.shape[0]
    act_dim = env.action_space.n

    agent = PPOAgent(obs_dim, act_dim)

    reward_history = []

    for episode in range(500):
        obs, _ = env.reset()
        done = False
        episode_reward = 0.0

        while not done:
            action, log_prob, value = agent.select_action(obs)
            next_obs, reward, terminated, truncated, _ = env.step(action)
            done = terminated or truncated

            agent.store_transition(obs, action, reward, done, log_prob, value)
            obs = next_obs
            episode_reward += reward

        # Learn after each episode
        loss_dict = agent.learn()
        reward_history.append(episode_reward)

        if episode % 20 == 0:
            avg_reward = np.mean(reward_history[-20:])
            print(
                f"Episode {episode:4d} | "
                f"Reward: {episode_reward:6.1f} | "
                f"Avg(20): {avg_reward:6.1f} | "
                f"PL: {loss_dict['policy_loss']:.4f} | "
                f"VL: {loss_dict['value_loss']:.4f} | "
                f"Ent: {loss_dict['entropy']:.4f}"
            )

    env.close()

    final_avg = np.mean(reward_history[-50:])
    print(f"\nFinal average reward (last 50 episodes): {final_avg:.1f}")
    if final_avg > 400:
        print("SUCCESS — agent learned to balance the pole!")
    else:
        print("Agent is still learning. Try running for more episodes.")


if __name__ == "__main__":
    main()
