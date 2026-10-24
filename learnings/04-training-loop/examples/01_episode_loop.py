"""
Episode Loop — The innermost loop of RL training.

Demonstrates the mechanics of one episode step by step, with
verbose output so you can see exactly what happens at each tick.

Uses CartPole for simplicity, but the structure is identical
to our arena fighter's training loop.

Run: python 01_episode_loop.py
"""

import gymnasium as gym
import numpy as np


def run_single_episode_verbose():
    """Run one episode with detailed output at each step."""
    env = gym.make("CartPole-v1")
    obs, info = env.reset(seed=42)

    print("=" * 60)
    print("ONE EPISODE — STEP BY STEP")
    print("=" * 60)
    print()
    print(f"Initial observation: {obs}")
    print(f"  [cart_pos, cart_vel, pole_angle, pole_angular_vel]")
    print()

    done = False
    step = 0
    total_reward = 0.0

    # Store transitions (like our agent's buffer)
    transitions = []

    while not done:
        # In real training, the policy network decides the action.
        # Here we use a simple heuristic for demonstration.
        action = 1 if obs[2] > 0 else 0  # Push right if pole leans right

        # Take one step
        next_obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated

        # Store the transition
        transitions.append({
            "step": step,
            "obs": obs.copy(),
            "action": "RIGHT" if action == 1 else "LEFT",
            "reward": reward,
            "done": done,
            "next_obs": next_obs.copy(),
        })

        # Print first 5 and last 3 steps
        if step < 5 or done or (done and step > 5):
            print(
                f"  Step {step:3d}: "
                f"action={transitions[-1]['action']:5s} → "
                f"reward={reward:+.1f}, "
                f"pole_angle={obs[2]:+.4f}, "
                f"done={done}"
            )

        if step == 5:
            print(f"  ... (skipping middle steps for brevity) ...")

        obs = next_obs
        total_reward += reward
        step += 1

    print()
    print(f"Episode ended after {step} steps")
    print(f"Total reward: {total_reward}")
    print(f"Transitions collected: {len(transitions)}")

    env.close()
    return transitions


def show_transition_buffer(transitions: list[dict]):
    """Show what the transition buffer looks like."""
    print()
    print("=" * 60)
    print("TRANSITION BUFFER")
    print("=" * 60)
    print()
    print("After the episode, we have a buffer of transitions:")
    print(f"  Length: {len(transitions)} transitions")
    print()
    print("Each transition contains:")
    t = transitions[0]
    for key, val in t.items():
        if isinstance(val, np.ndarray):
            print(f"  {key}: numpy array of shape {val.shape}")
        else:
            print(f"  {key}: {type(val).__name__} = {val}")

    print()
    print("This buffer is what PPO uses to:")
    print("  1. Compute advantages (GAE) — was each action good or bad?")
    print("  2. Update the policy — make good actions more likely")
    print("  3. Update the value net — improve state value predictions")
    print()
    print("After learn(), the buffer is CLEARED (PPO is on-policy).")


def show_episode_lifecycle():
    """Show the episode lifecycle for arena fighter."""
    print()
    print("=" * 60)
    print("ARENA FIGHTER EPISODE LIFECYCLE")
    print("=" * 60)
    print()
    print("  runner.reset()")
    print("    ├── Clear all projectiles")
    print("    ├── Respawn all players at random positions")
    print("    ├── Reset scores to 0")
    print("    ├── Set tick to 0")
    print("    ├── Set phase to ACTIVE (RL player triggers round start)")
    print("    └── Return initial observation (83 floats)")
    print()
    print("  loop:")
    print("    action = agent.select_action(obs)")
    print("    │   # Policy net: obs → (move_x, move_y, fire_prob)")
    print("    │")
    print("    obs, reward, done, info = runner.step(action)")
    print("    │   ├── Apply action to RL player")
    print("    │   │     player.accel_x = action[0]  # move_x")
    print("    │   │     player.accel_y = action[1]  # move_y")
    print("    │   │     player.fire_pressed = action[2] > 0.5")
    print("    │   │")
    print("    │   ├── BotSystem.compute_bot_controls()  # Heuristic bots act")
    print("    │   ├── PlayerSystem.step_players(dt)      # Move everyone")
    print("    │   ├── ProjectileSystem.update(dt)        # Move bullets, check hits")
    print("    │   ├── RoundSystem.step()                 # Check round timer")
    print("    │   │")
    print("    │   ├── Compute reward:")
    print("    │   │     kills = curr_score - prev_score")
    print("    │   │     deaths = curr_deaths - prev_deaths")
    print("    │   │     reward = 1.0 * kills - 0.5 * deaths")
    print("    │   │")
    print("    │   ├── Build new observation (ObservationBuilder)")
    print("    │   └── done = (phase != ACTIVE) or (tick >= max_ticks)")
    print("    │")
    print("    agent.store_transition(obs, action, reward, done, log_prob, value)")
    print()
    print("  agent.learn()  # PPO update")
    print("    ├── Compute GAE advantages")
    print("    ├── 4 epochs of mini-batch PPO updates")
    print("    └── Clear transition buffer")
    print()
    print("  Speed comparison:")
    print("    Real game:     1 episode ≈ 60 seconds (60 Hz, 3600 ticks)")
    print("    Headless:      1 episode ≈ 0.5 seconds (just computation)")
    print("    10,000 episodes: ~1.5 hours headless vs ~170 hours real-time")


if __name__ == "__main__":
    transitions = run_single_episode_verbose()
    show_transition_buffer(transitions)
    show_episode_lifecycle()
