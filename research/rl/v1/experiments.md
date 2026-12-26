# RL v1 experiment log

[Research index](../README.md) · [Retrospective](retrospective.md) · [Archive](archive.md)

## How to read the numbers

These are historical results transcribed from the [June 1–2 task log](https://github.com/ashwin133/Arena-Fighter/blob/84fee066fdb23febff628bd44489219cfc7d1435/.ai_agents/task.md) and [June 9–11 evaluation branch log](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/.ai_agents/task.md). No models were retrained for this retrospective.

“Average” is the trainer's reported final average reward. “Evaluation” is the reported final evaluation return with the recorded spread. The logs do not supply enough information to interpret the spread as a confidence interval. Neither column measures win rate. Reward functions, opponents, available actions and run lengths varied. Compare within a row to understand a run and avoid ranking models across rows.

## June 1–2, 2026 · One opponent, 63 inputs

| Run | Episodes | Change and starting point | Average | Evaluation | Solved |
| --- | ---: | --- | ---: | ---: | --- |
| A | 1 | Continued an existing model for roughly 2,000 ticks. Added corner penalty and changed hit cost from 0.5 to 1. | −14.0¹ | −8.2 ± 0.0 | Unreported |
| B | 2,000 | Fresh start. Replaced corner-only shaping with a penalty near any wall. | −16.289 | −254.0 ± 0.0 | No |
| C | 350 | Continued B with hit cost raised to 2. | −10.737 | −204.7 ± 0.0 | No |
| D | 300 | Continued C against a frozen copy of the same checkpoint. | −15.130 | −64.3 ± 17.9 | No |
| E | 300 | Further self-play after the live projectile velocity update. | −17.278 | −88.6 ± 21.3 | No |

¹ A is a single episode return. Its round lasted about 33.33 seconds. The log repeatedly names the same output file, so the surviving standalone model cannot be assigned to any one row with confidence.

**What changed between runs?** B to C changed the cost of a hit and continued training. C to D also changed the opponent. D to E added more training while the live adapter was changing. The archived log records the fix to frozen opponents' projectile observations *after* E. The historical self-play runs therefore cannot establish how well two fully projectile-aware policies would play against each other.

## June 11, 2026 · Four-stage curriculum, 90 inputs

The following command was recorded in the evaluation branch. It ran from `game_server/`. This is historical provenance. Use a fresh output directory for any reproduction to avoid overwriting saved models.

```sh
uv run --group training poe curriculum \
  --episodes-per-stage 200 --max-opponents 1 \
  --reward-policy score_boundary_potential \
  --round-length-seconds 30 \
  --output-root models/curriculum/20260610-200ep-fresh
```

| Stage | What the learner could do | Average | Evaluation | Solved |
| --- | --- | ---: | ---: | --- |
| 1 · Static shooter | Move while a stationary opponent fires | −86.917 | −340.7 ± 0.0 | No |
| 2 · Moving shooter | Move against a moving opponent | −90.881 | 0.0 ± 0.0 | No |
| 3 · Easy combat | Move and fire against the easy heuristic | −50.811 | −342.2 ± 0.0 | No |
| 4 · Self-play | Move and fire against a frozen copy of stage 3 | −57.773 | −341.5 ± 5.3 | No |

The [curriculum runner](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/curriculum.py) starts stage 1 fresh, then loads the previous stage's weights for each subsequent stage. Each received 200 episodes. The full sequence used 800 episodes, with no skill test between stages. These are four points along one training history.

**Why the second stage needs another look.** Firing is disabled in both dodge scenarios. A learner can finish with zero score by avoiding damage without ever encountering a dangerous trajectory. The shaping terms also contribute to the reported return. Stage 2's zero could reflect good evasive play, little exposure or another combination of reward components. The log lacks threat counts and matched replays to distinguish these explanations. The shared trainer threshold of +10 has no demonstrated link to proficient dodging.

## What was implemented but remains unproven

The [benchmark generator](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/benchmark.py) planned these five variants. We found the command generator, tests and curriculum log. We found no completed five-way comparison in the archived trees.

| Variant | Training question |
| --- | --- |
| `score_boundary` | How far do score and wall penalties alone get us? |
| `score_boundary_threat` | Does a per-step cost for danger reduce impacts? |
| `score_boundary_potential` | Does rewarding reductions in risk improve dodging? |
| `score_boundary_threat_potential` | Do the two signals help when combined? |
| `curriculum_potential` | Does staged practice transfer to combat? |

The generator passes the same episode count to direct training and to **each** of four curriculum stages. With a setting of 200, that is 200 versus 800 episodes. A fair comparison should fix the total environment steps and evaluate all variants against the same held-out encounters. Record both total steps and active combat time because episodes can end at different times.
