"""Diagram: Activation functions — ReLU, tanh, sigmoid."""
import matplotlib.pyplot as plt
import numpy as np

fig, axes = plt.subplots(1, 3, figsize=(15, 5))
fig.patch.set_facecolor("#1a1a2e")

x = np.linspace(-5, 5, 500)

activations = [
    {
        "name": "ReLU",
        "fn": np.maximum(0, x),
        "formula": "max(0, x)",
        "range": "[0, +inf)",
        "color": "#e94560",
        "use": "Hidden layers\n(introduces nonlinearity)",
    },
    {
        "name": "tanh",
        "fn": np.tanh(x),
        "formula": "(e^x - e^-x) / (e^x + e^-x)",
        "range": "[-1, +1]",
        "color": "#00d2ff",
        "use": "Movement output\n(bounded direction)",
    },
    {
        "name": "sigmoid",
        "fn": 1 / (1 + np.exp(-x)),
        "formula": "1 / (1 + e^-x)",
        "range": "[0, 1]",
        "color": "#ffd700",
        "use": "Fire probability\n(bounded probability)",
    },
]

for ax, act in zip(axes, activations):
    ax.set_facecolor("#16213e")
    ax.plot(x, act["fn"], color=act["color"], linewidth=3)
    ax.axhline(y=0, color="white", linewidth=0.5, alpha=0.3)
    ax.axvline(x=0, color="white", linewidth=0.5, alpha=0.3)

    ax.set_title(act["name"], fontsize=16, fontweight="bold", color=act["color"], pad=10)
    ax.set_xlabel("Input", fontsize=10, color="white")
    ax.set_ylabel("Output", fontsize=10, color="white")

    # Formula and range
    ax.text(0.05, 0.95, f"f(x) = {act['formula']}", fontsize=9,
            transform=ax.transAxes, va="top", color="white", family="monospace",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#16213e", edgecolor=act["color"], alpha=0.8))

    ax.text(0.05, 0.78, f"Range: {act['range']}", fontsize=9,
            transform=ax.transAxes, va="top", color="white", alpha=0.7)

    ax.text(0.05, 0.65, f"Used for:\n{act['use']}", fontsize=9,
            transform=ax.transAxes, va="top", color=act["color"], alpha=0.8)

    ax.tick_params(colors="white", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("white")
        spine.set_alpha(0.3)

    ax.set_xlim(-5, 5)

fig.suptitle("Activation Functions Used in Our Networks", fontsize=18, fontweight="bold",
             color="white", y=1.05)
plt.tight_layout()
plt.savefig("/Users/ashwin/Documents/VibeCodingProjects/arena-fighter/learnings/05-neural-networks/diagrams/02_activations.png",
            dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.close()
print("Saved 02_activations.png")
