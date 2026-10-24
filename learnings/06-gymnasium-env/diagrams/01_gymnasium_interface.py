"""Diagram: Gymnasium Env interface and how it wraps our game."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

fig, ax = plt.subplots(figsize=(14, 9))
ax.set_xlim(0, 14)
ax.set_ylim(0, 10)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

ax.text(7, 9.5, "Gymnasium Env Interface", fontsize=20, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(7, 9.0, "Standard API that connects any RL algorithm to any environment", fontsize=12,
        ha="center", va="center", color="white", alpha=0.6)

# ─── The two methods ───
reset_box = mpatches.FancyBboxPatch(
    (1, 6.5), 5.5, 2.0, boxstyle="round,pad=0.3", facecolor="#0f3460", edgecolor="#00d2ff", linewidth=2
)
ax.add_patch(reset_box)
ax.text(3.75, 8.1, "reset()", fontsize=16, fontweight="bold", ha="center", va="center", color="#00d2ff", family="monospace")
ax.text(3.75, 7.5, "Start a new episode", fontsize=11, ha="center", va="center", color="white")
ax.text(3.75, 7.0, "Returns: (observation, info)", fontsize=10, ha="center", va="center", color="white", alpha=0.7, family="monospace")

step_box = mpatches.FancyBboxPatch(
    (7.5, 6.5), 5.5, 2.0, boxstyle="round,pad=0.3", facecolor="#0f3460", edgecolor="#ffd700", linewidth=2
)
ax.add_patch(step_box)
ax.text(10.25, 8.1, "step(action)", fontsize=16, fontweight="bold", ha="center", va="center", color="#ffd700", family="monospace")
ax.text(10.25, 7.5, "Take one action, advance sim", fontsize=11, ha="center", va="center", color="white")
ax.text(10.25, 7.0, "Returns: (obs, reward,\n         terminated, truncated, info)", fontsize=9,
        ha="center", va="center", color="white", alpha=0.7, family="monospace")

# ─── terminated vs truncated ───
term_box = mpatches.FancyBboxPatch(
    (1, 4.2), 5.5, 1.8, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="#e94560", linewidth=2
)
ax.add_patch(term_box)
ax.text(3.75, 5.6, "terminated = True", fontsize=13, fontweight="bold", ha="center", va="center", color="#e94560", family="monospace")
ax.text(3.75, 5.1, "Episode ended naturally", fontsize=10, ha="center", va="center", color="white")
ax.text(3.75, 4.6, "Round timer expired (ROUND_END)\nValue of next state = 0", fontsize=9,
        ha="center", va="center", color="white", alpha=0.7)

trunc_box = mpatches.FancyBboxPatch(
    (7.5, 4.2), 5.5, 1.8, boxstyle="round,pad=0.2", facecolor="#16213e", edgecolor="#533483", linewidth=2
)
ax.add_patch(trunc_box)
ax.text(10.25, 5.6, "truncated = True", fontsize=13, fontweight="bold", ha="center", va="center", color="#533483", family="monospace")
ax.text(10.25, 5.1, "Episode cut short artificially", fontsize=10, ha="center", va="center", color="white")
ax.text(10.25, 4.6, "Max ticks exceeded (safety limit)\nValue of next state != 0", fontsize=9,
        ha="center", va="center", color="white", alpha=0.7)

# ─── Architecture layers ───
layers_y = 2.5
layer_h = 1.2

# SB3 / PPO
sb3_box = mpatches.FancyBboxPatch(
    (1, layers_y + layer_h + 0.3), 12, layer_h, boxstyle="round,pad=0.15",
    facecolor="#e94560", edgecolor="white", linewidth=2
)
ax.add_patch(sb3_box)
ax.text(7, layers_y + layer_h + 0.9, "RL Algorithm (PPO / SB3)", fontsize=14, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(7, layers_y + layer_h + 0.5, "Calls env.reset() and env.step(action) — knows nothing about arena internals",
        fontsize=9, ha="center", va="center", color="white", alpha=0.7)

# ArenaEnv wrapper
arena_box = mpatches.FancyBboxPatch(
    (1, layers_y - 0.1), 12, layer_h, boxstyle="round,pad=0.15",
    facecolor="#533483", edgecolor="white", linewidth=2
)
ax.add_patch(arena_box)
ax.text(7, layers_y + 0.5, "ArenaEnv (Gymnasium Wrapper)", fontsize=14, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(7, layers_y + 0.1, "Adapts TrainingRunner to Gymnasium API — defines observation_space, action_space",
        fontsize=9, ha="center", va="center", color="white", alpha=0.7)

# TrainingRunner + game systems
runner_box = mpatches.FancyBboxPatch(
    (1, layers_y - layer_h - 0.5), 12, layer_h, boxstyle="round,pad=0.15",
    facecolor="#0f3460", edgecolor="white", linewidth=2
)
ax.add_patch(runner_box)
ax.text(7, layers_y - layer_h + 0.1, "TrainingRunner → PlayerSystem + ProjectileSystem + ScoreSystem",
        fontsize=13, fontweight="bold", ha="center", va="center", color="white")
ax.text(7, layers_y - layer_h - 0.3, "Same production game code, running headlessly (no WebSocket, no browser)",
        fontsize=9, ha="center", va="center", color="white", alpha=0.7)

# Arrows between layers
for y_pos in [layers_y + layer_h + 0.3, layers_y - 0.1]:
    ax.annotate("", xy=(7, y_pos), xytext=(7, y_pos + 0.15),
                arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5))

# Swappability callout
callout = mpatches.FancyBboxPatch(
    (1, 0.2), 12, 0.7, boxstyle="round,pad=0.15", facecolor="#16213e", edgecolor="#ffd700", linewidth=1.5
)
ax.add_patch(callout)
ax.text(7, 0.55, "The Gymnasium API is the seam: swap PPO for SAC/DQN with ZERO changes to game code",
        fontsize=11, fontweight="bold", ha="center", va="center", color="#ffd700")

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/06-gymnasium-env/diagrams/01_gymnasium_interface.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 01_gymnasium_interface.png")
