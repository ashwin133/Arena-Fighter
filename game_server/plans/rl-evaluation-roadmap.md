# RL Evaluation and Dodging Improvement Roadmap

Last updated: 2026-06-09

## Purpose

This document defines the PR sequence for assessing RL model quality under different reward policies and improving projectile dodging in a controlled way.

The core principle is:

> Do not compare shaped training rewards across reward policies. Compare all checkpoints using the same reward-independent evaluation harness and the same seed/opponent protocol.

Training rewards are useful for debugging a single run. They are not a reliable measure of whether one reward policy produced a better combat agent, because each reward policy changes the scale and incentives of the objective.

## Current Constraints

- Projectile observations already include position and velocity: `(x, y, vx, vy)`.
- Projectile slots are currently sorted by proximity to the agent; keep this ordering for now.
- Default projectile slots: `15`.
- Observation includes the agent's own velocity.
- Current hit reward shaping is score-based:
  - hit landed: `+1`
  - getting hit: `-2`
  - boundary proximity penalty: up to `-0.2` per tick near sides/corners.
- Checkpoints trained before the own-velocity/15-projectile observation upgrade are incompatible with the current observation shape.

## Professional Evaluation Protocol

Every reward-policy experiment should follow this protocol:

1. Train one or more checkpoints for each reward policy.
2. Evaluate every checkpoint with the same evaluation environment.
3. Use the same fixed seed list for each checkpoint.
4. Use the same opponent setup for each checkpoint.
5. Report reward-independent gameplay metrics.
6. Keep shaped reward out of model-selection decisions except as a debugging signal.
7. Save per-episode metrics and aggregate summaries as machine-readable artifacts.

Recommended evaluation seed packs:

- `smoke`: 5 episodes, fast CI/developer check.
- `standard`: 100 episodes, normal comparison.
- `confidence`: 500+ episodes, final model selection.

Recommended primary model-selection metrics:

- `hits_taken_per_minute`
- `dodge_success_rate`
- `score_differential`
- `survival_time_seconds`
- `corner_time_fraction`

Recommended guardrail metrics:

- `hits_landed_per_minute`
- `fire_rate_per_minute`
- `stationary_time_fraction`
- `boundary_time_fraction`
- `action_entropy`
- `episode_length_ticks`

## PR Sequence

### PR 1 — Add Reward-Independent Evaluation Harness

**Goal**

Create a repeatable evaluation command that can score any checkpoint using fixed gameplay metrics, independent of the reward policy used during training.

**Scope**

- Add `game_server/training/evaluate.py`.
- Add evaluation config for:
  - checkpoint path,
  - episode count,
  - seed list / seed start,
  - max opponents,
  - max projectiles,
  - opponent difficulty,
  - optional frozen opponent checkpoint.
- Add metrics collection for:
  - score differential,
  - hits landed,
  - hits taken,
  - survival time,
  - shots fired,
  - boundary/corner occupancy,
  - stationary time,
  - episode length.
- Save outputs:
  - `summary.json`
  - `episodes.csv`
  - `config.json`
- Add experiment outputs to `.gitignore`.

**What this brings**

- A fair comparison mechanism for reward-policy variants.
- A baseline before changing observation or reward design.
- A repeatable artifact that can be reviewed in PRs and reproduced locally.

**Validation**

- Unit tests for metric aggregation.
- Unit tests for deterministic seed selection.
- Smoke test with a small episode count.
- Confirm evaluation does not use shaped training reward for model selection.

**Acceptance criteria**

- Running `python -m training.evaluate --model <path> --episodes 5` produces valid JSON/CSV artifacts.
- The same checkpoint and same seeds produce the same aggregate metrics within deterministic tolerance.

---

### PR 2 — Add Projectile Threat Geometry Metrics

**Goal**

Measure whether bullets are dangerous before changing the reward function.

**Scope**

- Add a pure threat-geometry helper, for example `game_server/training/projectile_threat.py`.
- For each projectile, compute:
  - relative position,
  - relative velocity,
  - time to closest approach,
  - closest approach distance,
  - time-to-impact estimate,
  - whether the projectile is incoming,
  - whether it is a threat within a fixed horizon.
- Add evaluation metrics:
  - `threats_seen`,
  - `threats_hit`,
  - `threats_dodged`,
  - `dodge_success_rate`,
  - `min_time_to_impact`,
  - `mean_closest_approach_distance`.

**What this brings**

- Separates "the model is bad at dodging" from "the environment rarely presents clean dodge opportunities."
- Makes projectile dodging measurable instead of relying on visual inspection.
- Provides the same risk primitive later used for threat penalty and potential shaping.

**Validation**

- Geometry unit tests for:
  - direct incoming projectile,
  - projectile moving away,
  - perpendicular near miss,
  - diagonal hit trajectory,
  - stationary/zero-relative-velocity edge case.
- Evaluation smoke test proving threat metrics appear in `summary.json`.

**Acceptance criteria**

- Threat metrics are emitted for every evaluation run.
- Known geometry fixtures classify threat/non-threat cases correctly.

---

### PR 3 — Upgrade Observation: Own Velocity and 15 Projectile Slots

**Goal**

Give the policy enough state to reason about dodge feasibility while preserving proximity-based projectile ordering.

**Scope**

- Add own velocity to the observation vector:
  - `own_vel_x`,
  - `own_vel_y`.
- Increase default projectile slots from `10` to `15`.
- Keep projectile sorting by proximity.
- Update headless training observation construction.
- Update live visualization observation construction.
- Add player velocity to live snapshots if needed for deployed RL agents:
  - protocol player snapshot,
  - `Player.snapshot()`,
  - client JSDoc/types,
  - snapshot adapter.
- Add bot-world velocity if needed for frozen RL self-play opponents:
  - `BotPlayerView`,
  - `BotSystem`,
  - `RLBotStrategy`.

**What this brings**

- The agent can distinguish "I am already dodging" from "I am stationary in danger."
- Relative motion is more Markovian for projectile avoidance.
- Fifteen projectile slots reduce information loss in busy lobbies.

**Validation**

- Observation shape unit tests.
- Observation-value tests for normalized own velocity.
- Snapshot adapter tests for velocity extraction.
- Bot system / RL strategy tests proving self-play opponents receive velocity-aware observations.
- Explicit checkpoint compatibility note in docs: old checkpoints are invalid after this PR.

**Acceptance criteria**

- `ObservationBuilder.obs_dim` changes predictably.
- Headless learner, frozen self-play opponent, and live visualization all build the same observation shape.
- Projectiles remain sorted by proximity.

---

### PR 4 — Reduce Global Fire Rate by 20%

**Goal**

Reduce projectile saturation by lowering fire rate for all players, including bots and humans.

**Status**

Implemented on this branch. The shared default cooldown is `0.625s`, which is a 20% fire-rate reduction from the previous `0.5s` cooldown.

**Scope**

- Increase fire cooldown by `25%`, because fire rate is inverse cooldown.
- Current training default is `0.5s`; new default should be `0.625s`.
- Apply consistently to:
  - live game combat config,
  - training default combat config,
  - tests that assume fire cooldown.

**What this brings**

- Fewer simultaneous bullets.
- Cleaner dodge opportunities.
- Less noisy credit assignment during early training.

**Validation**

- Unit test that a player cannot fire again before `0.625s`.
- Unit test or integration check that projectile count over a fixed interval decreases by roughly `20%`.
- Bot behavior tests still pass with the new cooldown.

**Acceptance criteria**

- Humans and bots share the same updated cooldown.
- Training and live game defaults do not diverge.

---

### PR 5 — Add Reward Policy Framework

**Goal**

Make reward experiments explicit, configurable, and auditable.

**Scope**

- Add a reward policy identifier to training config, for example:
  - `score_boundary`,
  - `score_boundary_threat`,
  - `score_boundary_potential`.
- Keep the current policy as the default.
- Split reward computation into named components:
  - score reward,
  - boundary penalty,
  - threat penalty,
  - potential shaping.
- Return reward component diagnostics in `info`.
- Add CLI flags to `training.train` for reward policy and coefficients.

**What this brings**

- Reward-policy changes become explicit experiment variables.
- Evaluation can record which reward policy produced each checkpoint.
- The code avoids ad-hoc reward edits between training runs.

**Validation**

- Unit tests for each reward-policy component.
- Env tests proving `info` includes component-level reward diagnostics.
- CLI parse tests or smoke tests for reward-policy flags.

**Acceptance criteria**

- Training can run with the current reward behavior under an explicit policy id.
- Reward components are visible in rollout diagnostics.

---

### PR 6 — Add Threat Penalty and Potential-Based Shaping

**Goal**

Use projectile trajectory risk to make dodge learning less sparse.

**Status**

Implemented on this branch. `training.train --reward-policy` supports `score_boundary`, `score_boundary_threat`, `score_boundary_potential`, and `score_boundary_threat_potential`.

**Scope**

- Reuse the threat geometry from PR 2.
- Add a threat risk score based on:
  - closest approach distance,
  - time-to-impact,
  - whether the projectile is incoming,
  - short prediction horizon.
- Add direct threat penalty:
  - penalize high-risk incoming projectiles.
- Add potential-based shaping:
  - compute `risk_before` and `risk_after`,
  - reward risk reduction,
  - penalize risk increase.
- Keep coefficients small initially.
- Emit diagnostics:
  - `threat_risk_before`,
  - `threat_risk_after`,
  - `threat_penalty`,
  - `potential_reward`.

**What this brings**

- The model receives immediate feedback before an actual hit occurs.
- Potential shaping rewards the act of dodging, not just being far from bullets.
- Threat penalty makes obviously dangerous states costly.

**Validation**

- Unit tests for risk scoring.
- Unit tests for potential shaping:
  - moving out of danger gives positive shaping,
  - moving into danger gives negative shaping,
  - irrelevant projectile gives near-zero shaping.
- Evaluation comparison:
  - baseline checkpoint vs threat-shaped checkpoint using fixed seeds.

**Acceptance criteria**

- Threat-shaped reward can be enabled/disabled via config.
- Evaluation metrics, not shaped rewards, drive model comparison.

---

### PR 7 — Add Curriculum Training Scenarios

**Goal**

Teach dodging in easier environments before full combat/self-play.

**Status**

Implemented on this branch. `training.train --scenario` supports `dodge_static_shooter`, `dodge_moving_shooter`, `combat_easy`, and `self_play`; `training.curriculum` chains staged training runs.

**Scope**

- Add scenario config to `ArenaEnv`, for example:
  - `dodge_static_shooter`: agent cannot/does not need to fire; one predictable shooter.
  - `dodge_moving_shooter`: shooter moves/aims with normal bot controls.
  - `combat_easy`: current easy bot combat.
  - `self_play`: frozen checkpoint opponent.
- Add a curriculum runner or train CLI options for staged runs:
  - stage name,
  - stage episodes,
  - checkpoint input/output between stages.
- Keep evaluation unchanged and reward-independent.

**What this brings**

- Reduces exploration difficulty.
- Lets us verify that the model can learn dodge mechanics before expecting full combat competence.
- Creates clear stage-by-stage failure points.

**Validation**

- Unit tests for scenario construction.
- Smoke training for a tiny number of episodes per scenario.
- Evaluation after each stage with the same metric suite.

**Acceptance criteria**

- A staged training command can produce a checkpoint after each curriculum phase.
- Each stage records its config and metrics.

---

### PR 8 — Add Experiment Runner and Report Generator

**Goal**

Run controlled comparisons across reward policies and summarize results professionally.

**Status**

Implemented on this branch. `training.experiment` evaluates multiple named checkpoints with identical eval settings and writes `report.md` / `report.json`.

**Scope**

- Add a small experiment runner, for example `training.experiment`.
- Support matrix inputs:
  - reward policy,
  - train seed,
  - eval seed pack,
  - opponent setup,
  - curriculum on/off.
- Generate:
  - per-run config,
  - training command log,
  - evaluation summary,
  - comparison table,
  - optional Markdown report.
- Keep heavy training out of CI.

**What this brings**

- A reproducible A/B framework.
- Less manual bookkeeping.
- Easy comparison of baseline vs threat penalty vs potential shaping vs curriculum.

**Validation**

- Dry-run mode test that prints planned commands without training.
- Unit tests for report aggregation.
- Smoke run with tiny episode counts.

**Acceptance criteria**

- One command can evaluate multiple checkpoints on the same seed pack.
- The report clearly ranks models by fixed gameplay metrics.

---

### PR 9 — Add Dodge Debug Visualization

**Goal**

Make dodge failures inspectable without guessing from aggregate metrics.

**Status**

Implemented on this branch. `training.evaluate --debug-replay-episodes N` writes per-frame JSON and HTML replay artifacts with projectile threat annotations.

**Scope**

- Add optional debug output from evaluation:
  - per-tick agent position/velocity,
  - projectile position/velocity,
  - threat score,
  - hit/dodge labels.
- Add a simple replay or overlay mode:
  - highlight threatening bullets,
  - draw predicted closest-approach line,
  - show time-to-impact.

**What this brings**

- Faster diagnosis of why a checkpoint fails.
- Visual proof that threat metrics match gameplay.
- Better human review before longer training runs.

**Validation**

- Unit tests for replay/debug serialization.
- Manual smoke check on one evaluation episode.

**Acceptance criteria**

- A failed dodge episode can be inspected with threat annotations.

---

### PR 10 — Run First Controlled Benchmark

**Goal**

Produce the first credible model comparison report.

**Status**

Implemented on this branch as a reproducible benchmark plan generator. `training.benchmark` writes the exact train/evaluate command report for the first controlled benchmark matrix.

**Scope**

- Train/evaluate at least these variants:
  - current baseline reward,
  - baseline + observation upgrade,
  - threat penalty,
  - potential shaping,
  - curriculum + potential shaping.
- Use the same evaluation seed pack and opponent setup for all variants.
- Publish a Markdown summary in `game_server/plans/` or an ignored experiment output copied into docs.

**What this brings**

- Evidence-based model selection.
- Clear answer to which reward policy improves dodging.
- A baseline for future RL changes.

**Validation**

- Report includes:
  - exact git SHA,
  - train commands,
  - eval commands,
  - model paths,
  - seed pack,
  - aggregate metrics,
  - confidence intervals or standard deviations.
- Selection is based on evaluation metrics, not shaped reward.

**Acceptance criteria**

- The selected model improves `hits_taken_per_minute` and/or `dodge_success_rate` without unacceptable drops in `score_differential` and `hits_landed_per_minute`.

## Suggested Initial Composite Score

Use a composite score only for ranking convenience. Always inspect the component metrics.

```text
eval_score =
  + 2.0 * score_differential
  + 1.0 * hits_landed_per_minute
  - 3.0 * hits_taken_per_minute
  + 1.5 * dodge_success_rate
  - 1.0 * corner_time_fraction
  - 0.5 * stationary_time_fraction
```

This should be treated as a starting point, not a permanent truth. The main value is forcing model selection to use stable gameplay metrics rather than shaped training reward.

## Recommended Implementation Order

1. Evaluation harness.
2. Threat geometry metrics.
3. Observation upgrade.
4. Fire-rate reduction.
5. Reward policy framework.
6. Threat penalty and potential shaping.
7. Curriculum scenarios.
8. Experiment runner and reports.
9. Debug visualization.
10. First controlled benchmark.

This order avoids changing the training objective before we can measure outcomes. It also keeps the highest-risk reward changes behind a metrics foundation.
