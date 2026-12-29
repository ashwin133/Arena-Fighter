# NNN · Short descriptive title

[Experiment index](../README.md) · [Method](../methodology.md)

**Decision** — Adopt, reject, repeat or pending. Give the reason in one sentence.

**Question** — What are we trying to learn?

**Prediction** — Before running, specify the expected change, minimum useful gain and acceptable trade-off.

**Test** — Name the baseline, one change, training budget, seed count, opponent, matched starts and checkpoint rule.

## Evidence

| Model | Selection | Games | Primary metric | Guardrail |
|---|---|---:|---:|---:|
| Baseline | Greedy | | | |
| Variant | Greedy | | | |
| Baseline | Sampled | | | |
| Variant | Sampled | | | |

Replace this line with the graph, averaging window, replay selection and links to metrics and configuration. Separate training from evaluation.

**Behaviour** — What did the agent actually do?

**Limit** — What could explain the result? Report uncertainty and failures.

**Next** — Which checkpoint and single change should we try?

<details>
<summary>Handoff checklist</summary>

- Fill in [config.json](config.json). Leave unknowns null.
- Add `metrics.csv`, a labelled graph and a replay. Link the raw logs, code revision, model and optimizer state.
- Verify a restart, add the index row and remove these instructions.

</details>
