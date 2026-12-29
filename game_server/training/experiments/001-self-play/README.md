# 001 · From pursuit to self-play

[Experiment index](../README.md) · [Method](../methodology.md) · [Settings](config.json) · 2026-12-29

**Resume from episode 65,000.** It had the highest greedy reward among the six self-play checkpoints tested. The [final replay](final-greedy.mp4) shows the first three greedy games at 70,000, at normal speed.

**Question** — Can staged practice teach evasion before the agent has to aim and fire?

**Prediction** — Isolating movement should make survival easier to learn than in [early direct training](../000-direct-training/README.md).

**Test** — Follow one policy through six stages. The [REINFORCE update](../methodology.md) uses ten games at a time.

### The 70,000-episode curriculum

| Stage | Episodes | Drill and purpose | Limit |
|---|---:|---|---:|
| 1 | 1–5,000 | Evade one homing bullet to learn continuous movement. | 10 s |
| 2 | 5,001–10,000 | Evade two homing bullets starting apart to practise changing direction. | 17 s |
| 3 | 10,001–17,500 | Randomize one to three homing bullets and their starts to vary the threat. | 30 s |
| 4 | 17,501–30,000 | Dodge one to three straight shots. Each replacement aims once at launch, so the agent can cross behind it. | 30 s |
| 5 | 30,001–45,000 | Fight two medium bots. Add firing, bouncing shots and hit protection. | 30 s |
| 6 | 45,001–70,000 | Fight a frozen, greedy copy of the 45,000 policy to measure progress against a fixed opponent. | 30 s |

![Reward and time alive over 70,000 training episodes, split at each change of drill](curriculum.png)

The graph follows the checkpoints that led to the final agent. Each line restarts after 100 games in the new stage. [Download the 100-game summaries](curriculum.csv).

**Why the drop at 30,000?** Dodging rewarded time alive and completion, with penalties for hits and wall proximity. Combat pays +0.1 per second and +1 per scoring hit. The learner’s first scoring hit taken ends the trial at −10, including self-hits. Compare reward within each stage. In self-play, mean survival rose from 8.4 seconds in the first 1,000 games to 17.4 in the last 1,000.

### What the agent learned

Each checkpoint faced the same 500 starts against the frozen opponent. Survival means lasting 30 seconds. All percentages use all 500 games.

| Greedy checkpoint | Seconds alive | Hits per game | Survived | Self-hit deaths | Mean reward |
|---|---:|---:|---:|---:|---:|
| 45,000 · start | 7.29 | 0.35 | 1.8% | 60.0% | −8.74 |
| 65,000 · selected | 19.95 | 1.30 | 32.2% | 31.2% | −3.49 |
| 70,000 · final | 19.21 | 1.14 | 30.0% | 39.0% | −3.94 |

Sampled survival continued to improve from 17.38 to 17.92 seconds over the last 5,000 games while greedy survival fell. [Compare both modes](progress.png) · [All evaluation metrics](metrics.csv)

### Limitations and next test

- **Wall following.** All 195 greedy self-hits at 70,000 were ricochets that struck at the boundary. A [separate wall-penalty run](../002-wall-penalty/README.md) recorded 44.6% self-hit deaths, up from 39.0%.
- **Learned behaviour.** A [hand-coded planner](../003-planner/README.md) improved survival even with the network’s preferences disabled. We retired it and excluded its results here.
- **Evidence.** One training seed and one fixed self-play opponent limit generalization. We haven’t compared this curriculum with direct training under identical rules and the same budget.

**Next test.** Add projectile lifetime as the only new input. Keep the opponent, seeds and rewards fixed. Compare greedy and sampled reward, survival and self-hits at the same checkpoints. The agent already sees wall distances and straight-line closest approach.

<details>
<summary>Run settings and recovery</summary>

Arena Fighter `1bc7239` · rl-sandbox 0.5.0 · seed 42 · self-play evaluation indices 100001–100500 · 60 Hz · two 128-unit hidden layers · per-tick discount 0.999. Adam’s learning rate halved from 0.0005 to 0.00025 after episode 25,000. Movement entropy weight decayed linearly from 0.05 at 40,000 to 0.005 at 50,000, then stayed fixed.

The local workspace package `playtests-50/duel-resume-001.zip` contains the 45k, 65k and 70k policies, Adam states, custom 114-input duel environment, logs and resume driver. The stock training CLI cannot recreate this setup by itself. The ZIP stays outside Git.

</details>
