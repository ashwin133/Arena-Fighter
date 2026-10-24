"""
Advantage Estimation (GAE) — the "how good was this action?" calculator.

This script demonstrates:
1. TD error (δ): was this step better or worse than expected?
2. GAE: combine TD errors into a smooth advantage estimate
3. Why advantage reduces variance compared to raw returns

No training loop here — just the math, with concrete numbers.

Run: python 02_advantage_estimation.py
"""

import numpy as np


def compute_td_errors(
    rewards: np.ndarray,
    values: np.ndarray,
    next_values: np.ndarray,
    dones: np.ndarray,
    gamma: float = 0.99,
) -> np.ndarray:
    """
    TD error: δ_t = r_t + γ * V(s_{t+1}) - V(s_t)

    Intuition:
    - V(s_t) is what the critic PREDICTED the future reward would be
    - r_t + γ * V(s_{t+1}) is a better estimate (one real reward + prediction)
    - δ_t > 0 means "this step was BETTER than expected"
    - δ_t < 0 means "this step was WORSE than expected"
    """
    # If done, there's no next state value
    next_values = next_values * (1.0 - dones)
    td_errors = rewards + gamma * next_values - values
    return td_errors


def compute_gae(
    td_errors: np.ndarray,
    dones: np.ndarray,
    gamma: float = 0.99,
    lam: float = 0.95,
) -> np.ndarray:
    """
    Generalized Advantage Estimation (GAE).

    A_t = δ_t + (γλ)δ_{t+1} + (γλ)²δ_{t+2} + ...

    - λ = 0: A_t = δ_t (just one-step TD — low variance, high bias)
    - λ = 1: A_t = full Monte Carlo return - V(s) (high variance, low bias)
    - λ = 0.95: sweet spot — smooth blend of short and long-term TD errors

    Computed backwards (like returns) for efficiency.
    """
    T = len(td_errors)
    advantages = np.zeros(T)
    gae = 0.0

    for t in reversed(range(T)):
        if dones[t]:
            gae = 0.0  # Reset at episode boundary
        gae = td_errors[t] + gamma * lam * gae
        advantages[t] = gae

    return advantages


def main():
    print("=" * 60)
    print("ADVANTAGE ESTIMATION WALKTHROUGH")
    print("=" * 60)

    # --- Scenario: 10 steps of a game episode ---
    # Imagine an agent fighting bots:
    # Steps 0-4: moving around, no kills (reward 0)
    # Step 5: gets a kill! (reward +1)
    # Steps 6-8: moving around again (reward 0)
    # Step 9: gets killed (reward -0.5), episode ends

    rewards = np.array([0, 0, 0, 0, 0, 1.0, 0, 0, 0, -0.5])
    dones = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 1])

    # Value network predictions (what the critic thinks each state is worth)
    # A good critic would predict higher values for states near the kill
    values = np.array([0.3, 0.4, 0.5, 0.6, 0.8, 0.2, 0.1, 0.1, 0.0, 0.0])
    next_values = np.array([0.4, 0.5, 0.6, 0.8, 0.2, 0.1, 0.1, 0.0, 0.0, 0.0])

    gamma = 0.99

    # Step 1: TD errors
    td_errors = compute_td_errors(rewards, values, next_values, dones, gamma)

    print("\n--- Step 1: TD Errors ---")
    print("δ_t = r_t + γ * V(s_{t+1}) - V(s_t)")
    print()
    for t in range(len(rewards)):
        nv = next_values[t] * (1 - dones[t])
        print(
            f"  Step {t}: δ = {rewards[t]:+.2f} + {gamma:.2f}*{nv:.2f} - {values[t]:.2f}"
            f" = {td_errors[t]:+.4f}"
            f"  {'← BETTER than expected' if td_errors[t] > 0.1 else ''}"
            f"{'← WORSE than expected' if td_errors[t] < -0.1 else ''}"
        )

    # Step 2: GAE advantages
    advantages = compute_gae(td_errors, dones, gamma, lam=0.95)

    print("\n--- Step 2: GAE Advantages (λ=0.95) ---")
    print("A_t = δ_t + (γλ)δ_{t+1} + (γλ)²δ_{t+2} + ...")
    print()
    for t in range(len(rewards)):
        print(
            f"  Step {t}: A = {advantages[t]:+.4f}"
            f"  {'← this action was GOOD' if advantages[t] > 0.1 else ''}"
            f"{'← this action was BAD' if advantages[t] < -0.1 else ''}"
        )

    # Step 3: Compare with different λ values
    print("\n--- Step 3: Effect of λ ---")
    print()
    for lam in [0.0, 0.5, 0.95, 1.0]:
        adv = compute_gae(td_errors, dones, gamma, lam=lam)
        print(f"  λ={lam:.2f}: advantages = [{', '.join(f'{a:+.3f}' for a in adv)}]")
    print()
    print("  λ=0.00: Only looks one step ahead (low variance, high bias)")
    print("  λ=0.50: Looks a few steps ahead")
    print("  λ=0.95: Looks many steps ahead (our default — good balance)")
    print("  λ=1.00: Looks at entire remaining episode (high variance, low bias)")

    # Step 4: Returns (for value network training)
    returns = advantages + values
    print("\n--- Step 4: Returns (targets for value network) ---")
    print("R_t = A_t + V(s_t)")
    print()
    for t in range(len(rewards)):
        print(
            f"  Step {t}: R = {advantages[t]:+.4f} + {values[t]:.4f} = {returns[t]:.4f}"
        )

    print("\n--- Key takeaways ---")
    print("1. TD error tells us: was THIS step better/worse than expected?")
    print("2. GAE combines TD errors to give credit across multiple steps")
    print("3. The kill at step 5 creates positive advantages for steps 0-5")
    print("   (the actions leading up to the kill were good!)")
    print("4. The death at step 9 creates negative advantages for steps 6-9")
    print("   (the actions leading to death were bad!)")
    print("5. PPO uses these advantages to update the policy:")
    print("   Positive A → make that action MORE likely")
    print("   Negative A → make that action LESS likely")


if __name__ == "__main__":
    main()
