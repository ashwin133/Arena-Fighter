"""Diagram: The RL core loop (Agent-Environment interaction)."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

fig, ax = plt.subplots(figsize=(10, 6))
ax.set_xlim(0, 10)
ax.set_ylim(0, 7)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

# Colors
AGENT_COLOR = "#e94560"
ENV_COLOR = "#0f3460"
ARROW_COLOR = "#e2e2e2"
TEXT_COLOR = "#e2e2e2"
ACCENT = "#16213e"

# Agent box
agent_box = mpatches.FancyBboxPatch(
    (1, 3.5), 3, 2, boxstyle="round,pad=0.3", facecolor=AGENT_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(agent_box)
ax.text(2.5, 4.8, "AGENT", fontsize=16, fontweight="bold", ha="center", va="center", color="white")
ax.text(2.5, 4.2, "(Neural Network)", fontsize=11, ha="center", va="center", color="white", alpha=0.8)
ax.text(2.5, 3.7, r"$\pi_\theta(a|s)$", fontsize=13, ha="center", va="center", color="white", fontstyle="italic")

# Environment box
env_box = mpatches.FancyBboxPatch(
    (6, 3.5), 3, 2, boxstyle="round,pad=0.3", facecolor=ENV_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(env_box)
ax.text(7.5, 4.8, "ENVIRONMENT", fontsize=16, fontweight="bold", ha="center", va="center", color="white")
ax.text(7.5, 4.2, "(Arena Game)", fontsize=11, ha="center", va="center", color="white", alpha=0.8)
ax.text(7.5, 3.7, "Physics + Rules", fontsize=11, ha="center", va="center", color="white", alpha=0.8)

# Arrow: Agent -> Environment (Action)
ax.annotate(
    "", xy=(6, 5.2), xytext=(4, 5.2),
    arrowprops=dict(arrowstyle="-|>", color="#ffd700", lw=2.5),
)
ax.text(5, 5.65, "ACTION", fontsize=12, fontweight="bold", ha="center", va="center", color="#ffd700")
ax.text(5, 5.35, "move_x, move_y, fire", fontsize=9, ha="center", va="center", color="#ffd700", alpha=0.8)

# Arrow: Environment -> Agent (Observation + Reward) - curved below
ax.annotate(
    "", xy=(4, 3.3), xytext=(6, 3.3),
    arrowprops=dict(arrowstyle="-|>", color="#00d2ff", lw=2.5, connectionstyle="arc3,rad=0.3"),
)
ax.text(5, 2.3, "OBSERVATION + REWARD", fontsize=12, fontweight="bold", ha="center", va="center", color="#00d2ff")
ax.text(5, 1.95, "83 floats (positions, angles, projectiles...) + scalar reward", fontsize=9, ha="center", va="center", color="#00d2ff", alpha=0.8)

# Title
ax.text(5, 6.6, "The RL Core Loop", fontsize=20, fontweight="bold", ha="center", va="center", color="white")

# Step labels
steps = [
    (0.5, 1.0, "1. Agent observes state"),
    (0.5, 0.6, "2. Agent picks action via policy"),
    (5.5, 1.0, "3. Environment steps forward"),
    (5.5, 0.6, "4. Returns new state + reward"),
]
for x, y, text in steps:
    ax.text(x, y, text, fontsize=10, ha="left", va="center", color=TEXT_COLOR, alpha=0.7)

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/01-ppo/diagrams/01_rl_core_loop.png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 01_rl_core_loop.png")
