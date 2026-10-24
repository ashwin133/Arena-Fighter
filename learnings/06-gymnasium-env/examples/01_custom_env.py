"""
Custom Gymnasium Environment — Building one from scratch.

Creates a simple "number guessing" environment to show how the
Gymnasium API works. Then shows how our ArenaEnv follows the same pattern.

Run: python 01_custom_env.py
"""

import gymnasium as gym
from gymnasium import spaces
import numpy as np


class NumberGuessingEnv(gym.Env):
    """
    Simple environment: guess a random number between 0 and 9.

    Observation: the distance to the target (normalized to [0, 1])
    Action: discrete — 0 to 9 (the guess)
    Reward: +1 if correct, -0.1 per wrong guess
    Episode ends when: correct guess or 10 attempts

    This is trivial, but shows every part of the Gymnasium API.
    """

    metadata = {"render_modes": ["human"]}

    def __init__(self, render_mode=None):
        super().__init__()

        # Define spaces — the MOST IMPORTANT part
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(1,),          # 1 feature: normalized distance
            dtype=np.float32,
        )
        self.action_space = spaces.Discrete(10)  # Guess 0-9

        self.target = 0
        self.attempts = 0
        self.last_guess = 0

    def reset(self, *, seed=None, options=None):
        """
        Start a new episode.

        Must return: (observation, info)
        """
        # Handle seeding for reproducibility
        super().reset(seed=seed)

        self.target = self.np_random.integers(0, 10)
        self.attempts = 0
        self.last_guess = 5  # Start with middle guess distance

        obs = self._get_obs()
        info = {"target": self.target}  # Optional debug info

        return obs, info

    def step(self, action):
        """
        Take one action (make a guess).

        Must return: (observation, reward, terminated, truncated, info)
        """
        self.attempts += 1
        self.last_guess = action
        distance = abs(action - self.target)

        # Compute reward
        if action == self.target:
            reward = 1.0        # Correct!
            terminated = True
        else:
            reward = -0.1       # Wrong guess penalty
            terminated = False

        # Truncate after 10 attempts
        truncated = self.attempts >= 10 and not terminated

        obs = self._get_obs()
        info = {
            "target": self.target,
            "distance": distance,
            "attempts": self.attempts,
        }

        return obs, reward, terminated, truncated, info

    def _get_obs(self):
        """Build observation: normalized distance from last guess to target."""
        distance = abs(self.last_guess - self.target) / 9.0  # Normalize to [0, 1]
        return np.array([distance], dtype=np.float32)


def demo_env_basics():
    """Show basic environment usage."""
    print("=" * 60)
    print("GYMNASIUM ENV BASICS")
    print("=" * 60)
    print()

    env = NumberGuessingEnv()

    # Check spaces
    print(f"Observation space: {env.observation_space}")
    print(f"  Shape: {env.observation_space.shape}")
    print(f"  Range: [{env.observation_space.low[0]}, {env.observation_space.high[0]}]")
    print()
    print(f"Action space: {env.action_space}")
    print(f"  N actions: {env.action_space.n}")
    print()

    # Run one episode
    print("--- Running one episode ---")
    obs, info = env.reset(seed=42)
    print(f"reset() → obs={obs}, info={info}")
    print(f"  (Target is {info['target']})")
    print()

    done = False
    step = 0
    while not done:
        # Random action for demo
        action = env.action_space.sample()

        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        step += 1

        print(
            f"  step({action}) → "
            f"obs={obs[0]:.3f}, "
            f"reward={reward:+.1f}, "
            f"terminated={terminated}, "
            f"truncated={truncated}"
            f"{'  ← Correct!' if terminated else ''}"
        )

    print(f"\nEpisode ended after {step} steps")


def demo_env_validation():
    """Show how Gymnasium validates environments."""
    print()
    print("=" * 60)
    print("ENVIRONMENT VALIDATION")
    print("=" * 60)
    print()

    env = NumberGuessingEnv()

    # Sample valid observations and actions
    print("Sampling from spaces:")
    for i in range(5):
        obs_sample = env.observation_space.sample()
        act_sample = env.action_space.sample()
        print(f"  Obs sample: {obs_sample}, Action sample: {act_sample}")

    print()

    # Validate that our env produces valid observations
    obs, _ = env.reset()
    is_valid = env.observation_space.contains(obs)
    print(f"Reset observation {obs} is valid: {is_valid}")

    obs, _, _, _, _ = env.step(env.action_space.sample())
    is_valid = env.observation_space.contains(obs)
    print(f"Step observation {obs} is valid: {is_valid}")
    print()
    print("If observations were out of bounds, SB3 would warn or crash.")
    print("This validation catches bugs in the observation builder.")


def show_arena_env_structure():
    """Show how our ArenaEnv follows the same pattern."""
    print()
    print("=" * 60)
    print("OUR ARENA ENV (same pattern)")
    print("=" * 60)
    print()

    print("class ArenaEnv(gym.Env):")
    print("    def __init__(self, config):")
    print("        self.runner = TrainingRunner(config)")
    print("        self.observation_space = Box(shape=(83,))  # 83 features")
    print("        self.action_space = Box(shape=(3,))        # move_x, move_y, fire")
    print()
    print("    def reset(self, *, seed=None, options=None):")
    print("        obs = self.runner.reset()  # Respawn all players")
    print("        return obs, {}             # obs, info")
    print()
    print("    def step(self, action):")
    print("        obs, reward, done, info = self.runner.step(action)")
    print("        terminated = done and info['reason'] == 'round_end'")
    print("        truncated = done and info['reason'] == 'max_ticks'")
    print("        return obs, reward, terminated, truncated, info")
    print()
    print("That's the ENTIRE SB3 migration layer. The runner does all the")
    print("heavy lifting; the Gym wrapper just adapts the interface.")
    print()
    print("Key differences from NumberGuessingEnv:")
    print("  - Continuous action space (Box) instead of Discrete")
    print("  - 83-dim observation instead of 1-dim (self + opponents + projectiles + global)")
    print("  - Episode = one game round (~3600 ticks)")
    print("  - Reward from kills/deaths instead of correct guesses")
    print("  - Same API, same loop, same algorithm")


if __name__ == "__main__":
    demo_env_basics()
    demo_env_validation()
    show_arena_env_structure()
