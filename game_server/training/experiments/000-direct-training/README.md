# 000 · Direct training against bots

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · [Metrics](metrics.csv)

**Decision** — Split combat into drills.

**Question** — Could REINFORCE learn a full match from scratch?

**Prediction** — Penalizing walls and hits would encourage evasion.

**Test** — In June 2026 the learner faced one bot for 2,000 games. We doubled the hit cost for 350 more, then ran two 300-game continuations against frozen policies.

## Evidence

The first two greedy returns were **−254.0** and **−204.7**. Neither run met the trainer’s success threshold. The frozen-opponent runs also fell short.

[Original task log](../../../../.ai_agents/task.md#L1254-L1285) · No verified replay survives for these runs.

**Limit** — The opponent and reward changed. Returns cannot tell us whether movement or shooting improved.

**Next** — [Isolate escape and dodging](../004-first-drills/README.md).
