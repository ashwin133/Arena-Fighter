# 004 · Corner escape and first dodge drill

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Keep both as diagnostic drills.

**Question** — Can we isolate positioning from shooting?

**Prediction** — Escape should get faster and dodge time should increase.

**Test** — Train separate policies for 500 games each. Corner escape lasts up to five seconds. The dodge drill lasts up to ten.

## Evidence

Corner escape time fell from **4.52 to 1.23 seconds** across the first and last 25 training games, and reward rose from 0.14 to 1.87. Dodge time went from 1.97 to 1.73 seconds.

![Corner escape and first dodge drill results](comparison.png)

Game 500 · [Corner escape](corner.mp4) · [Dodge](dodge.mp4)

**Limit** — These are training windows. A short game can also end in a hit.

**Next** — [Compare rewards on held-out starts](../005-dodge-rewards/README.md).
