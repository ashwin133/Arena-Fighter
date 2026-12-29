# 005 · Dodge rewards and action repetition

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Keep a fixed-direction control in every dodge test.

**Question** — Does rewarding clearance teach more than survival?

**Prediction** — A penalty for predicted danger should produce earlier turns.

**Test** — Train for 500 games per variant. Test greedily on 500 starts per drill. Vary shot direction, then introduce homing and hold each decision for six ticks.

## Evidence

On mixed launch angles, shaping increased mean survival from **3.93 to 5.85 s**. Moving southeast throughout also achieved 5.85 s. Against homing shots both learned policies averaged 1.99 s. Holding actions raised survival-only play to 2.28 s, below southeast at 2.58 s.

![Dodge rewards and action repetition results](comparison.png)

[Straight shots](straight.mp4) · [Homing with six-tick actions](homing.mp4) · Both show evaluation seed 100000.

**Limit** — The drills changed between rows. Only compare reward variants within a row.

**Next** — [Test batch updates](../006-batch-training/README.md).
