# 011 · Decaying the movement bonus

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Use the decaying branch for continued training.

**Question** — Why did greedy play outperform sampling?

**Prediction** — Reducing the movement bonus late in training should reduce unnecessary turns.

**Test** — At 50k, isolate firing and movement choices. Separately, repeat 40k–50k with a linear decay from 0.05 to 0.005 against the original constant bonus.

## Evidence

Greedy movement with sampled firing averaged **16.39 s**, close to fully greedy play at 16.46 s. With decay, greedy completion rose from 23.2% to 52.0% and sampled completion from 1.2% to 21.4%.

![Decaying the movement bonus results](comparison.png)

[Greedy excerpt · constant vs decay](decay.mp4) · In the CSV, fixedMove fixes the greedy direction and fixedFire chooses firing greedily given a sampled direction.

**Limit** — This finding comes from one training seed. The two-bot continuation starts at 50k. The self-play branch splits off earlier at 45k.

**Next** — [Hold the bonus at 0.005](../012-longer-training/README.md).
