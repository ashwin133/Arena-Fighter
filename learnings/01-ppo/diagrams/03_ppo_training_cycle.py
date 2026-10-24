"""Diagram: PPO training cycle flowchart."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

fig, ax = plt.subplots(figsize=(12, 8))
ax.set_xlim(0, 12)
ax.set_ylim(0, 9)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

COLORS = {
    "collect": "#0f3460",
    "compute": "#533483",
    "update": "#e94560",
    "discard": "#16213e",
}

def draw_step(ax, x, y, w, h, text, subtext, color, step_num):
    box = mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.2", facecolor=color, edgecolor="white", linewidth=2
    )
    ax.add_patch(box)
    # Step number badge
    circle = plt.Circle((x + 0.3, y + h - 0.3), 0.25, color="white", zorder=5)
    ax.add_patch(circle)
    ax.text(x + 0.3, y + h - 0.3, str(step_num), fontsize=11, fontweight="bold",
            ha="center", va="center", color=color, zorder=6)
    ax.text(x + w/2, y + h/2 + 0.15, text, fontsize=13, fontweight="bold",
            ha="center", va="center", color="white")
    ax.text(x + w/2, y + h/2 - 0.25, subtext, fontsize=9,
            ha="center", va="center", color="white", alpha=0.8)

# Title
ax.text(6, 8.5, "PPO Training Cycle", fontsize=22, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(6, 8.0, "One full update iteration", fontsize=12,
        ha="center", va="center", color="white", alpha=0.6)

# Step 1: Collect Rollout
draw_step(ax, 1, 5.5, 4.5, 1.5, "Collect Rollout",
          "Run policy for N steps\nStore (obs, action, reward, done, log_prob, value)", COLORS["collect"], 1)

# Step 2: Compute Advantages
draw_step(ax, 6.5, 5.5, 4.5, 1.5, "Compute Advantages",
          "GAE: A_t = δ_t + (γλ)δ_{t+1} + ...\nReturns: R_t = A_t + V(s_t)", COLORS["compute"], 2)

# Step 3: PPO Update (K epochs)
draw_step(ax, 1, 2.5, 4.5, 2.0, "PPO Update (K=4 epochs)",
          "For each mini-batch:\n• ratio = π_new/π_old\n• Clip ratio to [0.8, 1.2]\n• Loss = policy + value + entropy",
          COLORS["update"], 3)

# Step 4: Discard & Repeat
draw_step(ax, 6.5, 2.5, 4.5, 2.0, "Discard & Repeat",
          "Clear transition buffer\n(on-policy: old data is stale)\nLog metrics to TensorBoard\nSave checkpoint periodically",
          COLORS["discard"], 4)

# Arrows
arrow_props = dict(arrowstyle="-|>", color="white", lw=2)
# 1 -> 2
ax.annotate("", xy=(6.5, 6.25), xytext=(5.5, 6.25), arrowprops=arrow_props)
# 2 -> 3
ax.annotate("", xy=(5.5, 4.5), xytext=(6.5, 5.5), arrowprops=dict(arrowstyle="-|>", color="white", lw=2, connectionstyle="arc3,rad=0.3"))
# 3 -> 4
ax.annotate("", xy=(6.5, 3.5), xytext=(5.5, 3.5), arrowprops=arrow_props)
# 4 -> 1 (loop back)
ax.annotate("", xy=(3.25, 7.3), xytext=(8.75, 4.7),
            arrowprops=dict(arrowstyle="-|>", color="#ffd700", lw=2.5, connectionstyle="arc3,rad=-0.5"))
ax.text(8.5, 7.2, "REPEAT", fontsize=12, fontweight="bold", color="#ffd700")

# Key info box
info_box = mpatches.FancyBboxPatch(
    (1, 0.3), 10, 1.2, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="white", linewidth=1, alpha=0.5
)
ax.add_patch(info_box)
ax.text(6, 1.15, "Key: N=2048 steps | K=4 epochs | batch_size=64 | clip ε=0.2 | lr=3e-4",
        fontsize=11, ha="center", va="center", color="#ffd700")
ax.text(6, 0.65, "Each iteration: collect data → compute advantages → update policy → discard data → repeat",
        fontsize=10, ha="center", va="center", color="white", alpha=0.7)

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/01-ppo/diagrams/03_ppo_training_cycle.png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 03_ppo_training_cycle.png")
