"""Diagram: Reward hacking examples — what can go wrong."""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

fig, ax = plt.subplots(figsize=(14, 9))
ax.set_xlim(0, 14)
ax.set_ylim(0, 10)
ax.axis("off")
fig.patch.set_facecolor("#1a1a2e")

ax.text(7, 9.5, "Reward Hacking: When Agents Get Creative", fontsize=20, fontweight="bold",
        ha="center", va="center", color="white")
ax.text(7, 9.0, "Agents optimize EXACTLY what you measure — not what you intend", fontsize=12,
        ha="center", va="center", color="white", alpha=0.6)

BAD_COLOR = "#e94560"
GOOD_COLOR = "#00ff88"
BOX_COLOR = "#16213e"

examples = [
    {
        "y": 7.0,
        "reward": "+0.01 per step alive",
        "intended": "Learn survival skills",
        "actual": "Agent hides in corner,\nnever engages",
        "fix": "No survival bonus.\nKills are the objective.",
    },
    {
        "y": 5.0,
        "reward": "+0.1 for closeness\nto opponent",
        "intended": "Approach and fight",
        "actual": "Agent bumps into enemies\nwithout ever shooting",
        "fix": "Shaping 10-100x smaller\nthan kill reward.",
    },
    {
        "y": 3.0,
        "reward": "-0.01 per step\n(time penalty)",
        "intended": "Act quickly, don't idle",
        "actual": "Agent suicides immediately\nto end episode faster",
        "fix": "Remove time penalty.\nDeath penalty handles it.",
    },
    {
        "y": 1.0,
        "reward": "+1.0 per kill\n(only reward)",
        "intended": "Score as many\nkills as possible",
        "actual": "Agent spawn-camps\nweakest opponent only",
        "fix": "Add positioning variety\nvia curriculum training.",
    },
]

headers = [
    (1.5, 8.3, "Reward Signal"),
    (4.75, 8.3, "What You Wanted"),
    (8.0, 8.3, "What Agent Did"),
    (11.5, 8.3, "Our Fix"),
]

for x, y, text in headers:
    ax.text(x, y, text, fontsize=12, fontweight="bold", ha="center", va="center", color="#ffd700")

# Divider line
ax.plot([0.3, 13.7], [8.1, 8.1], color="white", linewidth=1, alpha=0.3)

for ex in examples:
    y = ex["y"]

    # Reward
    box = mpatches.FancyBboxPatch(
        (0.3, y - 0.5), 2.4, 1.3, boxstyle="round,pad=0.15", facecolor=BOX_COLOR, edgecolor="white", linewidth=1
    )
    ax.add_patch(box)
    ax.text(1.5, y + 0.15, ex["reward"], fontsize=9, ha="center", va="center", color="white", family="monospace")

    # Intended
    box2 = mpatches.FancyBboxPatch(
        (3.2, y - 0.5), 3.1, 1.3, boxstyle="round,pad=0.15", facecolor=BOX_COLOR, edgecolor=GOOD_COLOR, linewidth=1.5
    )
    ax.add_patch(box2)
    ax.text(4.75, y + 0.15, ex["intended"], fontsize=10, ha="center", va="center", color=GOOD_COLOR)

    # Arrow
    ax.text(6.55, y + 0.15, "→", fontsize=18, ha="center", va="center", color="white", alpha=0.5)

    # Actual (bad)
    box3 = mpatches.FancyBboxPatch(
        (6.8, y - 0.5), 3.1, 1.3, boxstyle="round,pad=0.15", facecolor=BOX_COLOR, edgecolor=BAD_COLOR, linewidth=1.5
    )
    ax.add_patch(box3)
    ax.text(8.35, y + 0.15, ex["actual"], fontsize=10, ha="center", va="center", color=BAD_COLOR)

    # Fix
    box4 = mpatches.FancyBboxPatch(
        (10.3, y - 0.5), 3.2, 1.3, boxstyle="round,pad=0.15", facecolor="#0f3460", edgecolor="#00d2ff", linewidth=1.5
    )
    ax.add_patch(box4)
    ax.text(11.9, y + 0.15, ex["fix"], fontsize=9, ha="center", va="center", color="#00d2ff")

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/03-reward-shaping/diagrams/02_reward_hacking.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 02_reward_hacking.png")
