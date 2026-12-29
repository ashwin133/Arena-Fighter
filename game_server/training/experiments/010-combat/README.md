# 010 · Combat against two medium bots

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Use the combat task to measure both evasion and shooting.

**Question** — Can the dodge policy learn to fight?

**Prediction** — Scoring hits should encourage firing while the cost of dying preserves evasion.

**Test** — Continue the 30k dodge policy to 50k. Add a second opponent slot with zero initial weights, enable shooting and ricochets, and end on the first scoring hit taken. Keep the movement bonus at 0.05.

## Evidence

Greedy survival rose from **4.80 to 16.46 s** and scoring hits from 0.59 to 2.99 per game. Sampled survival reached only 10.28 s.

![Combat against two medium bots results](comparison.png)

[Greedy excerpt · 30k vs 50k](combat.mp4) · The start was selected by median final survival.

**Limit** — This measures training progress in combat. A from-scratch policy under the same conditions would be needed to isolate transfer.

**Next** — [Investigate the greedy advantage](../011-entropy-decay/README.md).
