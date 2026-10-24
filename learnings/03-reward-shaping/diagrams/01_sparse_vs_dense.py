"""Diagram: Sparse vs Dense rewards with timeline visualization."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

fig, axes = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={"height_ratios": [1, 1]})
fig.patch.set_facecolor("#1a1a2e")

# Common setup
ticks = np.arange(0, 3600, 1)
np.random.seed(42)

for ax in axes:
    ax.set_facecolor("#16213e")
    ax.set_xlim(0, 3600)
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color("white")
        spine.set_alpha(0.3)

# --- Top: Sparse Rewards ---
ax1 = axes[0]
ax1.set_title("Sparse Rewards: Only at key events", fontsize=14, fontweight="bold", color="white", pad=10)

sparse_rewards = np.zeros(3600)
# Kill events
kill_ticks = [450, 1200, 1800, 2400, 3100]
death_ticks = [900, 2100, 3400]
for t in kill_ticks:
    sparse_rewards[t] = 1.0
for t in death_ticks:
    sparse_rewards[t] = -0.5

# Plot as stem
for t in kill_ticks:
    ax1.plot([t, t], [0, 1.0], color="#00ff88", linewidth=3, alpha=0.9)
    ax1.plot(t, 1.0, "o", color="#00ff88", markersize=8)
    ax1.text(t, 1.15, "KILL\n+1.0", fontsize=8, ha="center", va="bottom", color="#00ff88", fontweight="bold")

for t in death_ticks:
    ax1.plot([t, t], [0, -0.5], color="#e94560", linewidth=3, alpha=0.9)
    ax1.plot(t, -0.5, "o", color="#e94560", markersize=8)
    ax1.text(t, -0.65, "DEATH\n-0.5", fontsize=8, ha="center", va="top", color="#e94560", fontweight="bold")

ax1.axhline(y=0, color="white", linewidth=0.5, alpha=0.3)
ax1.set_ylim(-1.0, 1.5)
ax1.set_ylabel("Reward", fontsize=11, color="white")

# Shade zero regions
ax1.fill_between(ticks, 0, 0, alpha=0.05, color="white")
ax1.text(650, -0.85, "Long stretches of ZERO reward — hard for the agent to learn", fontsize=10,
         color="white", alpha=0.6, style="italic")

# --- Bottom: Dense (Shaped) Rewards ---
ax2 = axes[1]
ax2.set_title("Dense (Shaped) Rewards: Continuous guidance signal", fontsize=14, fontweight="bold", color="white", pad=10)

# Simulate dense shaping
dense_base = np.zeros(3600)
# Closeness shaping (oscillating small signal)
closeness = 0.02 * np.sin(np.linspace(0, 20, 3600)) + 0.01
# Aiming bonus (periodic small bumps)
aim = np.zeros(3600)
for t in range(0, 3600, 180):
    aim[t:t+30] = 0.02

dense_rewards = closeness + aim

# Add sparse events on top
for t in kill_ticks:
    dense_rewards[t] += 1.0
for t in death_ticks:
    dense_rewards[t] -= 0.5

# Smooth for visibility
window = 30
smoothed = np.convolve(dense_rewards, np.ones(window)/window, mode="same")

ax2.fill_between(ticks, 0, smoothed, where=smoothed >= 0, alpha=0.3, color="#00d2ff", label="Shaping signal")
ax2.fill_between(ticks, 0, smoothed, where=smoothed < 0, alpha=0.3, color="#e94560")
ax2.plot(ticks, smoothed, color="#00d2ff", linewidth=1, alpha=0.6)

# Overlay kill/death spikes
for t in kill_ticks:
    ax2.plot([t, t], [0, 1.0], color="#00ff88", linewidth=3, alpha=0.9)
    ax2.plot(t, 1.0, "o", color="#00ff88", markersize=6)
for t in death_ticks:
    ax2.plot([t, t], [0, -0.5], color="#e94560", linewidth=3, alpha=0.9)
    ax2.plot(t, -0.5, "o", color="#e94560", markersize=6)

ax2.axhline(y=0, color="white", linewidth=0.5, alpha=0.3)
ax2.set_ylim(-1.0, 1.5)
ax2.set_ylabel("Reward", fontsize=11, color="white")
ax2.set_xlabel("Game Tick (60 Hz, 3600 ticks = 60 seconds)", fontsize=11, color="white")

ax2.text(650, -0.85, "Continuous small signals GUIDE the agent between major events", fontsize=10,
         color="#00d2ff", alpha=0.8, style="italic")

# Key at bottom
ax2.text(2800, -0.85, "Shaping: ~0.01/step\nKill:     +1.0\nDeath:   -0.5",
         fontsize=9, color="white", family="monospace", alpha=0.7,
         bbox=dict(boxstyle="round,pad=0.3", facecolor="#16213e", edgecolor="white", alpha=0.5))

fig.suptitle("Reward Design: Sparse vs Dense", fontsize=20, fontweight="bold", color="white", y=1.02)
plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/03-reward-shaping/diagrams/01_sparse_vs_dense.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 01_sparse_vs_dense.png")
