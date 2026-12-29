# 007 · Pursuit observations and rewards

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Keep sampled and greedy evaluation separate.

**Question** — Can a single slower pursuer expose why the agent gets trapped?

**Prediction** — Longer credit assignment, wall distances and a wall cost should help the learner turn sooner.

**Test** — Run four comparisons, each with 5,000 games per policy and 500 evaluation starts. Use one persistent bullet at 400 units/s. After the danger test, use survival reward and vary one setting at a time.

## Evidence

Danger shaping raised greedy survival from **3.93 to 5.14 s**. With survival reward, increasing the discount from 0.99 to 0.999 reduced greedy time to 3.33 s. Wall distances raised it to 3.65 s. A wall cost lowered it to 3.23 s while sampled time rose from 4.08 to 4.92 s.

![Pursuit observations and rewards results](comparison.png)

[Wall cost comparison · training game 5,000](walls.mp4)

**Limit** — The controls differ by row. The observations include calculated projectile features.

**Next** — [Test exploration directly](../008-exploration/README.md).
