# 002 · Wall penalty and ricochets

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Reject this penalty for greedy play.

**Question** — Would less wall contact reduce self-hits?

**Prediction** — A rising cost near the edge should give the agent room to turn.

**Test** — Replay 45k–70k against the same frozen 45k bot. In the outer sixth, gradually cancel up to the full survival bonus at contact. Evaluate both policies on 500 matched starts using the original score.

## Evidence

At 70k, greedy wall contact fell from **91.7% to 89.8%** of ticks. Self-hit deaths rose from **39.0% to 44.6%**. All 195 original self-hits followed a bounce. The median delay from firing to impact was 4.25 seconds.

![Wall penalty and ricochets results](comparison.png)

[First two greedy games at 70k](greedy.mp4) · [Trace of a self-hit](ricochet.png)

**Limit** — One training seed. Sampled survival changed little, from 24.4% to 25.6%.

**Next** — Test a learned response to returning shots.
