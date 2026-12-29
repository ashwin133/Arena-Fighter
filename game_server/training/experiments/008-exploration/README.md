# 008 · Movement exploration

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Keep the bonus for early pursuit and revisit it later.

**Question** — Does rewarding varied movement prevent a single direction from dominating?

**Prediction** — An entropy bonus should help early exploration.

**Test** — After a three-seed pilot, compare weights 0 and 0.05 with the merged trainer. Both start from the same initialization. Evaluate on 500 matched ten-second games per mode.

## Evidence

At 5k the bonus raised greedy completion from **0% to 84.4%**. By 10k the gap narrowed to 89.2% versus 91.6%. Sampled completion at 10k favoured no bonus, 85.4% versus 62.0%.

![Movement exploration results](comparison.png)

[Training game 10,000](bonus.mp4) · [Pilot](pilot.csv) · [Prototype](prototype.csv)

**Limit** — The pilot and merged trainer aggregate losses differently. Their runs diverged. The main curriculum continued from the 5k bonus policy.

**Next** — [Add more projectiles](../009-bullet-patterns/README.md).
