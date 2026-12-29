# 003 · Predictive movement and spacing

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Retire the planner. Keep it as a benchmark.

**Question** — Can the learner avoid its own returning shots?

**Prediction** — Forecasting bounces and keeping distance should reduce collisions.

**Test** — Keep the 65k weights fixed. Compare raw decisions with a 36-tick forecast, firing preference and three spacing targets. Evaluate on 500 fresh starts against the frozen 45k bot.

## Evidence

Wide spacing raised completion from **38.8% to 98.8%**, but the agent spent 61% of decisions near a corner. Moderate spacing achieved **98.4%** with 16% near corners.

In a separate 500-game test, wide spacing reached 98.4% with the network and 98.2% with uniform action probabilities. A further 3,000-game training trial with forecasting did not beat wide spacing.

![Predictive movement and spacing results](comparison.png)

[First 15 seconds of the spacing comparison](spacing.mp4) · Left to right, original, moderate and wide.

**Limit** — The planner used simulator state and explicit physics. These scores do not measure learned evasion.

**Next** — Return to the [unassisted 65k policy](../001-self-play/README.md).
