"""Diagram: MLP architecture for actor-critic networks."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

fig, ax = plt.subplots(figsize=(14, 10))
ax.set_xlim(0, 14)
ax.set_ylim(0, 11)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

ax.text(7, 10.5, "Actor-Critic Neural Network Architecture", fontsize=20, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(7, 10.0, "Two separate networks — Policy (Actor) and Value (Critic)", fontsize=12,
        ha="center", va="center", color="white", alpha=0.6)

# ─── Shared input ───
input_y = 8.5
input_neurons = 8
input_label_x = 7
ax.text(input_label_x, input_y + 0.8, "Observation Input (83 floats)", fontsize=13,
        fontweight="bold", ha="center", color="#ffd700")

for i in range(input_neurons):
    x = 3.5 + i * 1.0
    circle = plt.Circle((x, input_y), 0.25, facecolor="#ffd700", edgecolor="white", linewidth=1.5, zorder=5)
    ax.add_patch(circle)

ax.text(3.5 + input_neurons * 1.0 + 0.3, input_y, "...", fontsize=16, color="#ffd700",
        ha="left", va="center")
ax.text(input_label_x, input_y - 0.5, "x, y, gun_angle, opp_dx, ..., proj_dx, proj_vel_dx, ...",
        fontsize=9, ha="center", color="white", alpha=0.6)

# ─── Policy Network (Left) ───
policy_x = 3.0
ax.text(policy_x, 7.3, "Policy Network (Actor)", fontsize=14, fontweight="bold",
        ha="center", color="#e94560")

# Hidden 1
h1_y = 6.2
h1_neurons = 6
for i in range(h1_neurons):
    x = 1.0 + i * 0.8
    circle = plt.Circle((x, h1_y), 0.22, facecolor="#e94560", edgecolor="white", linewidth=1, zorder=5, alpha=0.8)
    ax.add_patch(circle)
ax.text(1.0 + h1_neurons * 0.8 + 0.3, h1_y, "...", fontsize=14, color="#e94560", ha="left", va="center")
ax.text(policy_x, h1_y - 0.5, "Hidden Layer 1: 128 neurons + ReLU", fontsize=9,
        ha="center", color="white", alpha=0.7)

# Hidden 2
h2_y = 4.7
for i in range(h1_neurons):
    x = 1.0 + i * 0.8
    circle = plt.Circle((x, h2_y), 0.22, facecolor="#e94560", edgecolor="white", linewidth=1, zorder=5, alpha=0.6)
    ax.add_patch(circle)
ax.text(1.0 + h1_neurons * 0.8 + 0.3, h2_y, "...", fontsize=14, color="#e94560", ha="left", va="center")
ax.text(policy_x, h2_y - 0.5, "Hidden Layer 2: 128 neurons + ReLU", fontsize=9,
        ha="center", color="white", alpha=0.7)

# Output heads
# Movement head
move_y = 3.0
for i, label in enumerate(["mx", "my"]):
    x = 1.5 + i * 1.2
    circle = plt.Circle((x, move_y), 0.28, facecolor="#00d2ff", edgecolor="white", linewidth=1.5, zorder=5)
    ax.add_patch(circle)
    ax.text(x, move_y, label, fontsize=8, fontweight="bold", ha="center", va="center", color="white", zorder=6)
ax.text(2.1, move_y - 0.6, "tanh → [-1, 1]", fontsize=9, ha="center", color="#00d2ff")
ax.text(2.1, move_y - 0.95, "Movement", fontsize=10, fontweight="bold", ha="center", color="#00d2ff")

# Fire head
fire_x = 4.5
circle = plt.Circle((fire_x, move_y), 0.28, facecolor="#ffd700", edgecolor="white", linewidth=1.5, zorder=5)
ax.add_patch(circle)
ax.text(fire_x, move_y, "f", fontsize=8, fontweight="bold", ha="center", va="center", color="white", zorder=6)
ax.text(fire_x, move_y - 0.6, "sigmoid → [0, 1]", fontsize=9, ha="center", color="#ffd700")
ax.text(fire_x, move_y - 0.95, "Fire", fontsize=10, fontweight="bold", ha="center", color="#ffd700")

# Connections (simplified - a few lines)
for i in range(0, input_neurons, 2):
    for j in range(0, h1_neurons, 2):
        ax.plot([3.5 + i * 1.0, 1.0 + j * 0.8], [input_y - 0.25, h1_y + 0.22],
                color="white", linewidth=0.3, alpha=0.15)

for i in range(0, h1_neurons, 2):
    for j in range(0, h1_neurons, 2):
        ax.plot([1.0 + i * 0.8, 1.0 + j * 0.8], [h1_y - 0.22, h2_y + 0.22],
                color="white", linewidth=0.3, alpha=0.15)

# ─── Value Network (Right) ───
value_x = 11.0
ax.text(value_x, 7.3, "Value Network (Critic)", fontsize=14, fontweight="bold",
        ha="center", color="#533483")

# Hidden 1
for i in range(h1_neurons):
    x = 9.0 + i * 0.8
    circle = plt.Circle((x, h1_y), 0.22, facecolor="#533483", edgecolor="white", linewidth=1, zorder=5, alpha=0.8)
    ax.add_patch(circle)
ax.text(9.0 + h1_neurons * 0.8 + 0.3, h1_y, "...", fontsize=14, color="#533483", ha="left", va="center")
ax.text(value_x, h1_y - 0.5, "Hidden Layer 1: 128 neurons + ReLU", fontsize=9,
        ha="center", color="white", alpha=0.7)

# Hidden 2
for i in range(h1_neurons):
    x = 9.0 + i * 0.8
    circle = plt.Circle((x, h2_y), 0.22, facecolor="#533483", edgecolor="white", linewidth=1, zorder=5, alpha=0.6)
    ax.add_patch(circle)
ax.text(9.0 + h1_neurons * 0.8 + 0.3, h2_y, "...", fontsize=14, color="#533483", ha="left", va="center")
ax.text(value_x, h2_y - 0.5, "Hidden Layer 2: 128 neurons + ReLU", fontsize=9,
        ha="center", color="white", alpha=0.7)

# Value output
circle = plt.Circle((value_x, move_y), 0.35, facecolor="#00ff88", edgecolor="white", linewidth=2, zorder=5)
ax.add_patch(circle)
ax.text(value_x, move_y, "V", fontsize=12, fontweight="bold", ha="center", va="center", color="white", zorder=6)
ax.text(value_x, move_y - 0.65, "No activation", fontsize=9, ha="center", color="#00ff88")
ax.text(value_x, move_y - 1.0, "Value: expected\nfuture reward", fontsize=10, fontweight="bold",
        ha="center", color="#00ff88")

# Connections for value network
for i in range(0, input_neurons, 2):
    for j in range(0, h1_neurons, 2):
        ax.plot([3.5 + i * 1.0, 9.0 + j * 0.8], [input_y - 0.25, h1_y + 0.22],
                color="white", linewidth=0.3, alpha=0.15)

# Parameter count
param_box = mpatches.FancyBboxPatch(
    (1, 0.3), 12, 1.0, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="white", linewidth=1, alpha=0.5
)
ax.add_patch(param_box)
ax.text(7, 1.0, "Parameter Count:  Layer1: 83x128+128 = 10,752  |  Layer2: 128x128+128 = 16,512  |  Output: 128x3+3 = 387  |  Total: ~28K per network",
        fontsize=9, ha="center", va="center", color="white", family="monospace")
ax.text(7, 0.55, "Tiny by modern standards (GPT has trillions). Trains in minutes, not days.",
        fontsize=9, ha="center", va="center", color="white", alpha=0.6)

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/05-neural-networks/diagrams/01_mlp_architecture.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 01_mlp_architecture.png")
