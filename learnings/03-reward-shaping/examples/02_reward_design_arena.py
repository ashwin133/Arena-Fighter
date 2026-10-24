"""
Reward Design for Arena Fighter — Concrete examples.

This demonstrates our reward function with realistic game scenarios,
showing how different events translate to reward signals.

No training here — just the reward math with commentary.

Run: python 02_reward_design_arena.py
"""


def compute_step_reward(
    prev_score: int,
    curr_score: int,
    prev_deaths: int,
    curr_deaths: int,
) -> float:
    """
    Our primary reward function.

    +1.0 per kill (score delta)
    -0.5 per death

    The 2:1 kill/death ratio means:
    - Trading 1 kill for 1 death is profitable (+0.5 net)
    - This encourages aggressive play, not hiding
    """
    kill_reward = 1.0 * (curr_score - prev_score)
    death_penalty = -0.5 * (curr_deaths - prev_deaths)
    return kill_reward + death_penalty


def main():
    print("=" * 60)
    print("REWARD DESIGN FOR ARENA FIGHTER")
    print("=" * 60)

    # --- Scenario 1: Normal gameplay ---
    print("\n--- Scenario 1: A typical episode ---\n")

    events = [
        # (description, prev_score, curr_score, prev_deaths, curr_deaths)
        ("Tick 1-100: Moving around, no combat",     0, 0, 0, 0),
        ("Tick 101: Got a kill!",                     0, 1, 0, 0),
        ("Tick 102-200: Moving around again",         1, 1, 0, 0),
        ("Tick 201: Got killed",                      1, 1, 0, 1),
        ("Tick 202-300: Respawned, moving",           1, 1, 1, 1),
        ("Tick 301: Double kill! (2 kills at once)",  1, 3, 1, 1),
        ("Tick 302-500: No more action",              3, 3, 1, 1),
    ]

    total_reward = 0.0
    for desc, prev_s, curr_s, prev_d, curr_d in events:
        reward = compute_step_reward(prev_s, curr_s, prev_d, curr_d)
        total_reward += reward
        indicator = ""
        if reward > 0:
            indicator = " ★"
        elif reward < 0:
            indicator = " ✗"
        print(f"  {desc}")
        print(f"    Reward: {reward:+.1f}{indicator}")
        print()

    print(f"  Total episode reward: {total_reward:+.1f}")
    print(f"  (3 kills - 1 death × 0.5 = 3.0 - 0.5 = 2.5)")

    # --- Scenario 2: Why the kill/death ratio matters ---
    print("\n--- Scenario 2: Kill/death ratio comparison ---\n")

    scenarios = [
        ("Cautious player: 1 kill, 0 deaths", 1, 0),
        ("Aggressive player: 5 kills, 4 deaths", 5, 4),
        ("Kamikaze player: 2 kills, 6 deaths", 2, 6),
        ("Passive player: 0 kills, 0 deaths", 0, 0),
        ("Perfect player: 10 kills, 0 deaths", 10, 0),
    ]

    print(f"  {'Strategy':<45} {'Kills':>5} {'Deaths':>6} {'Reward':>7}")
    print(f"  {'─' * 45} {'─' * 5} {'─' * 6} {'─' * 7}")

    for desc, kills, deaths in scenarios:
        reward = kills * 1.0 + deaths * (-0.5)
        print(f"  {desc:<45} {kills:>5} {deaths:>6} {reward:>+7.1f}")

    print()
    print("  Notice: The aggressive player (5K/4D) earns more than the")
    print("  cautious player (1K/0D). This is by design — we WANT the")
    print("  agent to engage in combat, not hide in corners.")
    print()
    print("  But the kamikaze player (2K/6D) earns negative reward.")
    print("  Trading 1 kill for 3 deaths is unprofitable.")

    # --- Scenario 3: Reward hacking examples ---
    print("\n--- Scenario 3: Potential reward hacking ---\n")

    print("  What if we added: +0.01 per step alive?")
    print("  → Agent gets 0.01 × 3600 = +36.0 per episode just for surviving")
    print("  → That's way more than kills (+1.0 each)")
    print("  → Agent learns to HIDE, never engage")
    print("  → FIX: Don't add survival bonus, or make it tiny (0.001)")
    print()
    print("  What if we added: +0.1 per step near an opponent?")
    print("  → Agent bumps into opponents without shooting")
    print("  → Gets closeness reward without risking death")
    print("  → FIX: Make closeness reward MUCH smaller than kill reward")
    print()
    print("  What if kill reward was +0.1 instead of +1.0?")
    print("  → Death penalty (-0.5) dominates")
    print("  → Agent learns to never engage (avoiding -0.5 > seeking +0.1)")
    print("  → FIX: Keep kill reward > |death penalty|")

    # --- Scenario 4: Potential-based shaping ---
    print("\n--- Scenario 4: Safe reward shaping (potential-based) ---\n")

    print("  Potential function: Φ(s) = -distance_to_nearest / arena_diagonal")
    print("  Shaping reward: F = γ * Φ(s') - Φ(s)")
    print()

    # Demonstrate with concrete numbers
    gamma = 0.99
    arena_diagonal = 2828.0  # sqrt(2000² + 2000²)

    steps = [
        ("Agent moves closer",  1500.0, 1200.0),
        ("Agent moves closer",  1200.0, 800.0),
        ("Agent moves closer",  800.0, 400.0),
        ("Agent gets kill",     400.0, 1500.0),  # Respawn far away
    ]

    print(f"  {'Event':<25} {'Old dist':>8} {'New dist':>8} {'Shaping':>10}")
    print(f"  {'─' * 25} {'─' * 8} {'─' * 8} {'─' * 10}")

    for desc, old_dist, new_dist in steps:
        old_phi = -old_dist / arena_diagonal
        new_phi = -new_dist / arena_diagonal
        F = gamma * new_phi - old_phi
        print(f"  {desc:<25} {old_dist:>8.0f} {new_dist:>8.0f} {F:>+10.4f}")

    print()
    print("  The shaping reward is small (~0.01) compared to kills (1.0).")
    print("  It guides the agent toward opponents but doesn't overpower the")
    print("  primary objective.")
    print()
    print("  Mathematically, potential-based shaping CANNOT change the optimal")
    print("  policy — it only speeds up learning.")


if __name__ == "__main__":
    main()
