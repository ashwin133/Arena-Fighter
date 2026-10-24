"""Diagram: Training convergence diagnostics — what healthy vs unhealthy looks like."""
import matplotlib.pyplot as plt
import numpy as np

fig, axes = plt.subplots(2, 3, figsize=(16, 10))
fig.patch.set_facecolor("#1a1a2e")
fig.suptitle("Training Diagnostics: What to Watch", fontsize=20, fontweight="bold", color="white", y=1.02)

np.random.seed(42)
episodes = np.arange(0, 500)

metrics = [
    {
        "title": "Episode Reward (mean)",
        "healthy": lambda e: -2 + 10 * (1 - np.exp(-e / 150)) + np.random.normal(0, 0.5, len(e)),
        "unhealthy": lambda e: -1 + np.random.normal(0, 1.5, len(e)),
        "healthy_label": "Trending up",
        "unhealthy_label": "Flat (not learning)",
        "ylabel": "Reward",
    },
    {
        "title": "Policy Loss",
        "healthy": lambda e: 0.05 * np.exp(-e / 200) + np.random.normal(0, 0.005, len(e)),
        "unhealthy": lambda e: 0.1 + 0.3 * np.abs(np.sin(e / 30)) + np.random.normal(0, 0.05, len(e)),
        "healthy_label": "Small & stable",
        "unhealthy_label": "Large spikes (unstable)",
        "ylabel": "Loss",
    },
    {
        "title": "Value Loss",
        "healthy": lambda e: 5 * np.exp(-e / 100) + 0.5 + np.random.normal(0, 0.2, len(e)),
        "unhealthy": lambda e: 5 + 2 * np.sin(e / 50) + np.random.normal(0, 0.5, len(e)),
        "healthy_label": "Decreasing",
        "unhealthy_label": "Stuck high",
        "ylabel": "Loss",
    },
    {
        "title": "Entropy",
        "healthy": lambda e: 1.5 * np.exp(-e / 300) + 0.3 + np.random.normal(0, 0.02, len(e)),
        "unhealthy": lambda e: 1.5 * np.exp(-e / 20) + np.random.normal(0, 0.01, len(e)),
        "healthy_label": "Slowly decreasing",
        "unhealthy_label": "Collapses to 0 (premature)",
        "ylabel": "Entropy",
    },
    {
        "title": "Clip Fraction",
        "healthy": lambda e: 0.15 + 0.05 * np.sin(e / 100) + np.random.normal(0, 0.02, len(e)),
        "unhealthy": lambda e: 0.6 + np.random.normal(0, 0.1, len(e)),
        "healthy_label": "10-30% range",
        "unhealthy_label": ">50% (LR too high)",
        "ylabel": "Fraction",
    },
    {
        "title": "Episode Length",
        "healthy": lambda e: 2000 + 1500 * (1 - np.exp(-e / 200)) + np.random.normal(0, 100, len(e)),
        "unhealthy": lambda e: np.full(len(e), 3600.0) + np.random.normal(0, 10, len(e)),
        "healthy_label": "Varies (active play)",
        "unhealthy_label": "Always max (doing nothing)",
        "ylabel": "Ticks",
    },
]

for idx, (ax, metric) in enumerate(zip(axes.flat, metrics)):
    ax.set_facecolor("#16213e")

    healthy = metric["healthy"](episodes)
    unhealthy = metric["unhealthy"](episodes)

    # Smooth for readability
    window = 15
    smooth_h = np.convolve(healthy, np.ones(window)/window, mode="valid")
    smooth_u = np.convolve(unhealthy, np.ones(window)/window, mode="valid")
    ep_smooth = episodes[:len(smooth_h)]

    ax.plot(ep_smooth, smooth_h, color="#00ff88", linewidth=2, label=metric["healthy_label"])
    ax.plot(ep_smooth, smooth_u, color="#e94560", linewidth=2, linestyle="--", label=metric["unhealthy_label"])

    ax.set_title(metric["title"], fontsize=12, fontweight="bold", color="white", pad=8)
    ax.set_ylabel(metric["ylabel"], fontsize=9, color="white")
    ax.set_xlabel("Episode", fontsize=9, color="white")
    ax.legend(fontsize=8, facecolor="#16213e", edgecolor="white", labelcolor="white", loc="best")

    ax.tick_params(colors="white", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("white")
        spine.set_alpha(0.3)

plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/04-training-loop/diagrams/02_convergence_diagnostics.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 02_convergence_diagnostics.png")
