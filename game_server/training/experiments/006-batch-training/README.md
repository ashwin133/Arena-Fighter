# 006 · Batching REINFORCE updates

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Carry ten-game batches into pursuit.

**Question** — Does normalizing returns across games improve learning?

**Prediction** — A batch should preserve differences between good and bad episodes.

**Test** — Compare one and ten games per update for 500 training games on each of five seeds. Keep six ticks per decision.

## Evidence

With danger shaping, greedy survival averaged **1.98 → 2.64 s** across seeds. Survival-only training moved from 2.51 to 2.63 s. Later single-seed tests at 1k and 5k failed to pull consistently ahead of fixed southeast.

![Batching REINFORCE updates results](comparison.png)

[Five-seed results](batches.csv) · [Episode 5,000 with forecasts](homing.mp4)

**Limit** — The batch size also changes the number of optimizer steps. The later 5k trial added projectile forecasts.

**Next** — [Simplify to one slower pursuer](../007-pursuit-inputs/README.md).
