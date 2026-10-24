"""Diagram: Training loop flow with episode/update structure."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

fig, ax = plt.subplots(figsize=(14, 9))
ax.set_xlim(0, 14)
ax.set_ylim(0, 10)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

ax.text(7, 9.5, "Training Loop Architecture", fontsize=20, fontweight="bold",
        ha="center", va="center", color="white")

# Outer loop
outer = mpatches.FancyBboxPatch(
    (0.5, 0.5), 13, 8.2, boxstyle="round,pad=0.3", facecolor="none",
    edgecolor="#ffd700", linewidth=2, linestyle="--"
)
ax.add_patch(outer)
ax.text(1.0, 8.4, "OUTER LOOP: for episode in range(10,000)", fontsize=12,
        fontweight="bold", color="#ffd700")

# Inner loop (episode)
inner = mpatches.FancyBboxPatch(
    (1.0, 3.5), 7, 4.2, boxstyle="round,pad=0.3", facecolor="none",
    edgecolor="#00d2ff", linewidth=2, linestyle="--"
)
ax.add_patch(inner)
ax.text(1.5, 7.4, "INNER LOOP: while not done (~3600 ticks)", fontsize=11,
        fontweight="bold", color="#00d2ff")

# Steps inside inner loop
steps_inner = [
    (1.5, 6.2, 2.8, 0.9, "#0f3460", "1. Observe", "obs = current state"),
    (4.8, 6.2, 2.8, 0.9, "#533483", "2. Act", "action = policy(obs)\n+ sample for exploration"),
    (1.5, 4.5, 2.8, 0.9, "#0f3460", "3. Step", "next_obs, reward, done\n= env.step(action)"),
    (4.8, 4.5, 2.8, 0.9, "#533483", "4. Store", "buffer.add(obs, action,\nreward, log_prob, value)"),
]

for x, y, w, h, color, title, sub in steps_inner:
    box = mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.15", facecolor=color, edgecolor="white", linewidth=1.5
    )
    ax.add_patch(box)
    ax.text(x + w/2, y + h - 0.25, title, fontsize=11, fontweight="bold",
            ha="center", va="center", color="white")
    ax.text(x + w/2, y + 0.25, sub, fontsize=8, ha="center", va="center",
            color="white", alpha=0.8)

# Arrows inside inner loop
ax.annotate("", xy=(4.8, 6.65), xytext=(4.3, 6.65), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5))
ax.annotate("", xy=(1.5, 5.8), xytext=(4.5, 6.2), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5, connectionstyle="arc3,rad=0.4"))
ax.annotate("", xy=(4.8, 4.95), xytext=(4.3, 4.95), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5))

# Learning step (outside inner, inside outer)
learn_box = mpatches.FancyBboxPatch(
    (8.5, 5.0), 4.5, 2.5, boxstyle="round,pad=0.3", facecolor="#e94560", edgecolor="white", linewidth=2
)
ax.add_patch(learn_box)
ax.text(10.75, 7.0, "5. LEARN (PPO Update)", fontsize=13, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(10.75, 6.3, "Compute GAE advantages", fontsize=10,
        ha="center", va="center", color="white")
ax.text(10.75, 5.9, "4 epochs over mini-batches", fontsize=10,
        ha="center", va="center", color="white")
ax.text(10.75, 5.5, "Clip ratio, update weights", fontsize=10,
        ha="center", va="center", color="white")
ax.text(10.75, 5.1, "Clear buffer", fontsize=10,
        ha="center", va="center", color="white", alpha=0.7)

# Arrow from inner loop done to learn
ax.annotate("", xy=(8.5, 5.8), xytext=(8.0, 5.8),
            arrowprops=dict(arrowstyle="-|>", color="white", lw=2))
ax.text(8.25, 6.2, "done!", fontsize=10, fontweight="bold", color="#00d2ff", ha="center")

# Logging step
log_box = mpatches.FancyBboxPatch(
    (8.5, 3.0), 4.5, 1.5, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="white", linewidth=1.5
)
ax.add_patch(log_box)
ax.text(10.75, 4.1, "6. Log & Checkpoint", fontsize=12, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(10.75, 3.5, "Episode reward, losses, entropy\nSave model every N episodes", fontsize=9,
        ha="center", va="center", color="white", alpha=0.8)

ax.annotate("", xy=(10.75, 4.5), xytext=(10.75, 5.0), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5))

# Timeline at bottom
timeline_y = 1.5
ax.plot([1, 13], [timeline_y, timeline_y], color="white", linewidth=1, alpha=0.3)

milestones = [
    (1.5, "Ep 0\nRandom\n-2.0 reward"),
    (4.0, "Ep 100\nLearning\n-0.5 reward"),
    (6.5, "Ep 500\nGetting kills\n+1.5 reward"),
    (9.0, "Ep 2000\nBeats easy\n+4.0 reward"),
    (11.5, "Ep 10000\nBeats hard\n+8.0 reward"),
]

for x, text in milestones:
    ax.plot(x, timeline_y, "o", color="#ffd700", markersize=8)
    ax.text(x, timeline_y - 0.7, text, fontsize=8, ha="center", va="top",
            color="white", alpha=0.7)

ax.text(7, 0.3, "Training Timeline (illustrative rewards)", fontsize=11,
        fontweight="bold", ha="center", va="center", color="#ffd700")

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/04-training-loop/diagrams/01_training_flow.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 01_training_flow.png")
