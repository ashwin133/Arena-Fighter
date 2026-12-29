# 013 · Entropy and learning rate

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Keep the 60k checkpoints for confirmation.

**Question** — Can either change preserve greedy performance?

**Prediction** — Reducing exploration or taking smaller optimizer steps could stabilize greedy play.

**Test** — Restore the same 55k model and Adam state for both tests. Change only the movement bonus or only the learning rate. Compare with the unmodified two-bot run through 70k.

## Evidence

At 70k, greedy reward was **−0.67 original, +2.27 entropy decay and +2.74 lower learning rate**. Both variants achieved their highest measured greedy reward at 60k. Sampled reward at 70k favoured decay.

![Entropy and learning rate results](comparison.png)

[Greedy excerpt · original, decay, lower rate](tuning.mp4)

**Limit** — The paired 95% bootstrap interval for the greedy reward difference between variants included zero. It measures variation across starts, not training seeds.

**Next** — Repeat the two changes independently across training seeds before combining them.
