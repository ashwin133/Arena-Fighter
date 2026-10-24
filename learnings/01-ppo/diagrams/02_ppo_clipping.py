"""Diagram: PPO clipped surrogate objective visualization."""
import matplotlib.pyplot as plt
import numpy as np

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.patch.set_facecolor("#1a1a2e")

epsilon = 0.2
r = np.linspace(0.3, 2.0, 500)

for ax_idx, (ax, adv_sign, title) in enumerate(zip(
    axes,
    [1.0, -1.0],
    ["Advantage > 0 (good action)", "Advantage < 0 (bad action)"],
)):
    ax.set_facecolor("#16213e")
    A = adv_sign

    # Unclipped
    unclipped = r * A

    # Clipped
    clipped_r = np.clip(r, 1 - epsilon, 1 + epsilon)
    clipped = clipped_r * A

    # PPO objective = min(unclipped, clipped)
    ppo = np.minimum(unclipped, clipped)

    ax.plot(r, unclipped, color="#ffd700", linewidth=2, linestyle="--", alpha=0.6, label="Unclipped: r(θ) × A")
    ax.plot(r, clipped, color="#00d2ff", linewidth=2, linestyle="--", alpha=0.6, label="Clipped: clip(r, 0.8, 1.2) × A")
    ax.plot(r, ppo, color="#e94560", linewidth=3, label="PPO objective: min(...)")

    # Clip region
    ax.axvspan(1 - epsilon, 1 + epsilon, alpha=0.1, color="white")
    ax.axvline(x=1 - epsilon, color="white", linewidth=1, linestyle=":", alpha=0.4)
    ax.axvline(x=1 + epsilon, color="white", linewidth=1, linestyle=":", alpha=0.4)
    ax.axvline(x=1.0, color="white", linewidth=1, linestyle="-", alpha=0.3)

    ax.set_xlabel("Policy ratio r(θ) = π_new / π_old", fontsize=11, color="white")
    ax.set_ylabel("Objective L(θ)", fontsize=11, color="white")
    ax.set_title(title, fontsize=14, fontweight="bold", color="white", pad=10)
    ax.legend(fontsize=9, loc="upper left" if adv_sign > 0 else "lower left",
              facecolor="#16213e", edgecolor="white", labelcolor="white")

    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color("white")
        spine.set_alpha(0.3)

    # Annotation
    if adv_sign > 0:
        ax.annotate(
            "Clipping prevents\ntoo much increase",
            xy=(1.2, 1.2), xytext=(1.5, 0.6),
            fontsize=10, color="#e94560",
            arrowprops=dict(arrowstyle="->", color="#e94560", lw=1.5),
        )
    else:
        ax.annotate(
            "Clipping prevents\ntoo much decrease",
            xy=(0.8, 0.8), xytext=(0.5, 0.3),
            fontsize=10, color="#e94560",
            arrowprops=dict(arrowstyle="->", color="#e94560", lw=1.5),
        )

fig.suptitle("PPO Clipped Surrogate Objective (ε = 0.2)", fontsize=18, fontweight="bold", color="white", y=1.02)
plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/01-ppo/diagrams/02_ppo_clipping.png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 02_ppo_clipping.png")
