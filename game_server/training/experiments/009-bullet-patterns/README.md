# 009 · Changing bullet patterns

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Retain the straight-shot stage as a bridge to combat.

**Question** — Does pursuit practice transfer to other trajectories?

**Prediction** — Varying the count and launch geometry should improve evasion on unfamiliar layouts.

**Test** — Branch from the one- or two-bullet checkpoint. Each row compares its own earlier and later policies on matched starts. The homing-only branch used 500 starts per bullet count, the others 500 total per mode.

## Evidence

Greedy completion rose from **59.9% to 80.0%** on variable homing shots. Sampled completion fell from 43.1% to 35.4%. Straight-shot completion fell from 30.4% at 17.5k to 16.2% at 25k and recovered to 25.0% at 35k.

![Changing bullet patterns results](comparison.png)

Training replays · [Two at 10k](two.mp4) · [Homing at 20k](homing.mp4) · [Mixed at 24k](mixed.mp4) · [Straight at 34k](straight.mp4) · [By count](by-count.csv)

**Limit** — These are separate paths with different opponents, horizons and budgets. Combat started from the 30k straight-shot checkpoint.

**Next** — [Introduce two armed bots](../010-combat/README.md).
