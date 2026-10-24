"""Diagram: Arena fighter observation vector layout (83 features)."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

fig, ax = plt.subplots(figsize=(16, 10))
ax.set_xlim(0, 16)
ax.set_ylim(0, 11)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

# Title
ax.text(8, 10.5, "Observation Vector Layout (83 features)", fontsize=20, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(8, 10.0, "What the neural network 'sees' each tick", fontsize=12,
        ha="center", va="center", color="white", alpha=0.6)

# Color coding
SELF_COLOR = "#e94560"
OPP_COLOR = "#0f3460"
PROJ_COLOR = "#b8860b"
GLOBAL_COLOR = "#533483"

# --- Self features (indices 0-2) ---
self_box = mpatches.FancyBboxPatch(
    (0.5, 8.2), 3.5, 1.4, boxstyle="round,pad=0.15", facecolor=SELF_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(self_box)
ax.text(2.25, 9.2, "Self State", fontsize=13, fontweight="bold", ha="center", va="center", color="white")
ax.text(2.25, 8.8, "indices [0-2]", fontsize=9, ha="center", va="center", color="#ffd700")
ax.text(2.25, 8.45, "own_x, own_y, gun_angle\nAll normalized [0, 1]", fontsize=8,
        ha="center", va="center", color="white", alpha=0.8)

# --- Opponent features (indices 3-27) ---
for i in range(5):
    alpha = 1.0 if i < 3 else 0.5
    x = 0.3 + i * 3.1
    box = mpatches.FancyBboxPatch(
        (x, 5.8), 2.9, 1.8, boxstyle="round,pad=0.15", facecolor=OPP_COLOR,
        edgecolor="white", linewidth=2, alpha=alpha
    )
    ax.add_patch(box)
    start = 3 + i * 5
    end = start + 4
    ax.text(x + 1.45, 7.15, f"Opp {i+1}", fontsize=11, fontweight="bold",
            ha="center", va="center", color="white", alpha=alpha)
    ax.text(x + 1.45, 6.75, f"[{start}-{end}]", fontsize=9,
            ha="center", va="center", color="#ffd700", alpha=alpha)
    ax.text(x + 1.45, 6.2, "dx, dy, dist\nangle, gun_angle", fontsize=7,
            ha="center", va="center", color="white", alpha=alpha * 0.8)
    if i >= 3:
        ax.text(x + 1.45, 5.95, "(zero-padded)", fontsize=7,
                ha="center", va="center", color="#ffd700", alpha=0.6)

# --- Projectile features (indices 28-77) ---
# Show 5 explicitly + "..." for the remaining 5
for j in range(5):
    alpha = 1.0 if j < 3 else 0.5
    x = 0.3 + j * 3.1
    box = mpatches.FancyBboxPatch(
        (x, 3.2), 2.9, 1.8, boxstyle="round,pad=0.15", facecolor=PROJ_COLOR,
        edgecolor="white", linewidth=2, alpha=alpha
    )
    ax.add_patch(box)
    start = 28 + j * 5
    end = start + 4
    ax.text(x + 1.45, 4.55, f"Proj {j+1}", fontsize=11, fontweight="bold",
            ha="center", va="center", color="white", alpha=alpha)
    ax.text(x + 1.45, 4.15, f"[{start}-{end}]", fontsize=9,
            ha="center", va="center", color="#ffd700", alpha=alpha)
    ax.text(x + 1.45, 3.6, "rel_dx, rel_dy\nvel_dx, vel_dy\npresent {0,1}", fontsize=7,
            ha="center", va="center", color="white", alpha=alpha * 0.8)

# "+5 more" indicator
ax.text(15.7, 4.1, "+5 more\nslots\n[53-77]", fontsize=9, fontweight="bold",
        ha="center", va="center", color=PROJ_COLOR, alpha=0.7)

# --- Global features (indices 78-82) ---
global_box = mpatches.FancyBboxPatch(
    (0.5, 1.5), 5, 1.2, boxstyle="round,pad=0.15", facecolor=GLOBAL_COLOR, edgecolor="white", linewidth=2
)
ax.add_patch(global_box)
ax.text(3, 2.35, "Global State", fontsize=13, fontweight="bold", ha="center", va="center", color="white")
ax.text(3, 1.95, "indices [78-82]", fontsize=9, ha="center", va="center", color="#ffd700")
ax.text(3, 1.65, "tick_norm + phase one-hot [W, A, RE, CD]", fontsize=8,
        ha="center", va="center", color="white", alpha=0.8)

# --- Legend ---
legend_items = [
    (SELF_COLOR, "Self (3 features)"),
    (OPP_COLOR, "Per-Opponent (5 features x 5 slots = 25)"),
    (PROJ_COLOR, "Per-Projectile (5 features x 10 slots = 50)"),
    (GLOBAL_COLOR, "Global (5 features)"),
]
for i, (color, label) in enumerate(legend_items):
    box = mpatches.FancyBboxPatch(
        (7, 2.35 - i * 0.5), 0.35, 0.3, boxstyle="round,pad=0.05",
        facecolor=color, edgecolor="white", linewidth=1
    )
    ax.add_patch(box)
    ax.text(7.55, 2.5 - i * 0.5, label, fontsize=10, ha="left", va="center", color="white")

# --- Normalization callout ---
callout = mpatches.FancyBboxPatch(
    (4.5, 8.2), 11, 1.4, boxstyle="round,pad=0.2", facecolor="#16213e",
    edgecolor="#ffd700", linewidth=2
)
ax.add_patch(callout)
ax.text(10, 9.2, "Normalization Rules", fontsize=13, fontweight="bold",
        ha="center", va="center", color="#ffd700")
norm_text = (
    "Position:  x / arena_width     → [0, 1]     Proj vel:  vx / max_speed  → [-1, 1]\n"
    "Angle:     angle / 2π          → [0, 1]     Present:   one-hot flag     → {0, 1}\n"
    "Relative:  dx / arena_diagonal → [-1, 1]    Phase:     one-hot encoding → {0, 1}"
)
ax.text(10, 8.55, norm_text, fontsize=9, ha="center", va="center",
        color="white", family="monospace", linespacing=1.5)

# --- Array visualization at bottom ---
arr_y = 0.4
total = 83
cell_w = 16.0 / (total + 2)
start_x = 0.5
for i in range(total):
    if i < 3:
        color = SELF_COLOR
    elif i < 28:
        color = OPP_COLOR
    elif i < 78:
        color = PROJ_COLOR
    else:
        color = GLOBAL_COLOR
    rect = plt.Rectangle((start_x + i * cell_w, arr_y), cell_w - 0.01, 0.25,
                          facecolor=color, edgecolor="white", linewidth=0.3, alpha=0.7)
    ax.add_patch(rect)

ax.text(start_x + total * cell_w / 2, 0.15, "← 83-float numpy array →",
        fontsize=10, ha="center", va="center", color="white", alpha=0.5)

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/02-observation-action-spaces/diagrams/01_observation_vector.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 01_observation_vector.png")
