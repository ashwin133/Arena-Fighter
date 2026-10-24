"""Diagram: Action space mapping from network output to game input."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

fig, ax = plt.subplots(figsize=(14, 7))
ax.set_xlim(0, 14)
ax.set_ylim(0, 8)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

# Title
ax.text(7, 7.5, "Action Space: Network Output → Game Input", fontsize=20, fontweight="bold",
        ha="center", va="center", color="white")

NET_COLOR = "#e94560"
MAP_COLOR = "#533483"
GAME_COLOR = "#0f3460"

# Network output
net_box = mpatches.FancyBboxPatch(
    (0.5, 4.0), 3.5, 2.5, boxstyle="round,pad=0.3", facecolor=NET_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(net_box)
ax.text(2.25, 6.0, "Network Output", fontsize=14, fontweight="bold", ha="center", va="center", color="white")
ax.text(2.25, 5.4, "3 raw floats", fontsize=11, ha="center", va="center", color="white", alpha=0.8)
ax.text(2.25, 4.8, "[-∞, +∞]", fontsize=12, ha="center", va="center", color="#ffd700", family="monospace")
ax.text(2.25, 4.3, "output[0], output[1], output[2]", fontsize=9, ha="center", va="center", color="white", alpha=0.7)

# Activation mapping
map_box = mpatches.FancyBboxPatch(
    (5.0, 4.0), 3.5, 2.5, boxstyle="round,pad=0.3", facecolor=MAP_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(map_box)
ax.text(6.75, 6.0, "Activation Functions", fontsize=14, fontweight="bold", ha="center", va="center", color="white")
ax.text(6.75, 5.3, "tanh(out[0]) → move_x", fontsize=10, ha="center", va="center", color="#00d2ff", family="monospace")
ax.text(6.75, 4.8, "tanh(out[1]) → move_y", fontsize=10, ha="center", va="center", color="#00d2ff", family="monospace")
ax.text(6.75, 4.3, "sigmoid(out[2]) → fire_p", fontsize=10, ha="center", va="center", color="#ffd700", family="monospace")

# Game input
game_box = mpatches.FancyBboxPatch(
    (9.5, 4.0), 4, 2.5, boxstyle="round,pad=0.3", facecolor=GAME_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(game_box)
ax.text(11.5, 6.0, "Game Input", fontsize=14, fontweight="bold", ha="center", va="center", color="white")
ax.text(11.5, 5.3, "move_x  [-1, +1]  ← joystick X", fontsize=10, ha="center", va="center", color="#00d2ff", family="monospace")
ax.text(11.5, 4.8, "move_y  [-1, +1]  ← joystick Y", fontsize=10, ha="center", va="center", color="#00d2ff", family="monospace")
ax.text(11.5, 4.3, "fire    {T, F}    ← trigger", fontsize=10, ha="center", va="center", color="#ffd700", family="monospace")

# Arrows
arrow_props = dict(arrowstyle="-|>", color="white", lw=2)
ax.annotate("", xy=(5.0, 5.25), xytext=(4.0, 5.25), arrowprops=arrow_props)
ax.annotate("", xy=(9.5, 5.25), xytext=(8.5, 5.25), arrowprops=arrow_props)

# Training vs Inference comparison
train_box = mpatches.FancyBboxPatch(
    (0.5, 0.8), 6, 2.2, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="#00d2ff", linewidth=2
)
ax.add_patch(train_box)
ax.text(3.5, 2.6, "During Training (Exploration)", fontsize=13, fontweight="bold",
        ha="center", va="center", color="#00d2ff")
ax.text(3.5, 2.0, "move ~ Normal(mean=tanh(out), std=learned)", fontsize=10,
        ha="center", va="center", color="white", family="monospace")
ax.text(3.5, 1.5, "fire ~ Bernoulli(p=sigmoid(out))", fontsize=10,
        ha="center", va="center", color="white", family="monospace")
ax.text(3.5, 1.05, "Sampling adds randomness for exploration", fontsize=9,
        ha="center", va="center", color="white", alpha=0.6)

infer_box = mpatches.FancyBboxPatch(
    (7.5, 0.8), 6, 2.2, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="#ffd700", linewidth=2
)
ax.add_patch(infer_box)
ax.text(10.5, 2.6, "During Inference (Exploitation)", fontsize=13, fontweight="bold",
        ha="center", va="center", color="#ffd700")
ax.text(10.5, 2.0, "move = tanh(out)  (use mean directly)", fontsize=10,
        ha="center", va="center", color="white", family="monospace")
ax.text(10.5, 1.5, "fire = sigmoid(out) > 0.5", fontsize=10,
        ha="center", va="center", color="white", family="monospace")
ax.text(10.5, 1.05, "Deterministic: always pick the best action", fontsize=9,
        ha="center", va="center", color="white", alpha=0.6)

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/02-observation-action-spaces/diagrams/02_action_mapping.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 02_action_mapping.png")
