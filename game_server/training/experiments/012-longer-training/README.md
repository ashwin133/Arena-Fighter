# 012 · Longer combat training

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Save intermediate policies and evaluate both modes.

**Question** — Does the improvement continue beyond 50k?

**Prediction** — A low exploration bonus should let the policy refine its decisions.

**Test** — Continue the two-bot decay branch for 20,000 more games. Hold the bonus and learning rate fixed. Evaluate every 5,000 episodes.

## Evidence

Sampled survival improved from **16.28 to 22.09 s**. Greedy reward peaked at +3.30 at 55k and fell to −0.67 by 70k. Using 55k movement with 70k firing gave +2.10. Using 55k firing with 70k movement gave +1.20.

![Longer combat training results](comparison.png)

[Greedy excerpt · 50k vs 70k](continued.mp4) · [Movement and firing tests](actions.csv)

**Limit** — The policy learns from sampled actions. Greedy execution can change abruptly when two actions have similar probabilities. The swaps test behaviour, not the cause of the weight changes.

**Next** — [Fork both tests from 55k](../013-combat-tuning/README.md).
