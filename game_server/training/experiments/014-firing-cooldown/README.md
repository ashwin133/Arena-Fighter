# 014 · One second between shots

[Index](../README.md) · [Settings](config.json) · [Checkpoint selection](selection.csv) · [Fresh starts](metrics.csv)

**Decision** — Keep the original 65k policy for comparison. The new 70k agent lived longer on average and hit itself less often, with similar full-round survival.

**Test** — Double the cooldown for everyone. Resume [001](../001-self-play/README.md) at 30k with matching weights and Adam state. Repeat 15k games against two medium bots and 25k against the new frozen 45k policy. Keep seeds, rewards and schedules fixed.

**Selection** — 50k had the highest greedy reward on 500 starts against the new opponent. It fell behind on fresh starts. The graph shows training and selection.

![Self-play reward and time alive](progress.png)

**Fresh starts** — Greedy performance averaged equally across the two frozen 45k opponents. Each faced the same 500 new layouts under the one-second rule.

| Policy | Seconds alive | Survived 30 s | Self-hit deaths | Hits/game | Reward |
|---|---:|---:|---:|---:|---:|
| Original 65k | 22.15 | 57.5% | 25.0% | 0.902 | −1.13 |
| Retrained 50k | 23.21 | 53.1% | 22.0% | 0.909 | −1.46 |
| Retrained 70k | 23.67 | 56.7% | 19.1% | 0.932 | −1.03 |

**Limit** — One training seed. The final model gained reward against the new opponent and lost a little against the original. Repeat with independent seeds before changing the baseline.
