# Arena Fighter RL v1 retrospective

[Research index](../README.md) · [Experiment log](experiments.md) · [Archive and recovery](archive.md)

## What did we achieve?

We trained a policy in a headless version of Arena Fighter, loaded it as an opponent and connected it to a live lobby. We could watch the same game through the browser while a learned policy supplied player controls. We later built tools to compare policies and inspect individual dodge attempts.

**We still cannot say whether training produced a better fighter than a simple heuristic.** The recorded runs report training and evaluation rewards under changing conditions. None of the runs with a recorded solved flag passed the trainer's threshold. That leaves open how much the agent learned about individual skills. The most useful thing to carry forward is a way to answer that question with observable gameplay.

## How the pieces fit together

| Period | Work | Evidence |
| --- | --- | --- |
| February–March 2026 | Heuristic bots gained movement and firing strategies under player-like rotation constraints. Strategy interfaces gave a learned policy a place to supply controls. | [Setup history](https://github.com/ashwin133/Arena-Fighter/tree/5b855a33373a3e5da8d8bd7b6ce032c5dbba08da/game_server/app/room) |
| June 1–2 | Connected a checkpoint to a lobby, experimented with boundary and hit penalties, then trained against a saved opponent. | [Original pipeline and task log](https://github.com/ashwin133/Arena-Fighter/blob/84fee066fdb23febff628bd44489219cfc7d1435/.ai_agents/task.md) |
| June 9–11 | Added independent evaluation, projectile threat analysis, new observations, reward components, staged training, comparison reports and annotated replay. Ran four stages. | [Evaluation roadmap](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/plans/rl-evaluation-roadmap.md) and [recorded runs](experiments.md) |
| August–October | Updated the optional trainer package on a separate branch and checked in learning materials and five selected model files. | [Preservation log](https://github.com/ashwin133/Arena-Fighter/blob/0a71c192313d7ab6558e3fb078a6a70df91b30a7/.ai_agents/task.md) |
| December | The live game added per-player freeze and recovery. Historical policies predate those conditions. | [Combat changes](https://github.com/ashwin133/Arena-Fighter/pull/15) |

### One decision in the arena

1. The [Gymnasium environment](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/arena_env.py) builds a room with a learner and opponents. It advances a synchronous simulation at 60 ticks per simulated second using the game's player, projectile, score and round systems.
2. A fixed-length observation describes the learner, opponents, projectiles, time and phase. The policy selects one of **18 actions**. The nine movement choices are idle plus eight compass directions. Each can be paired with fire on or off. The gun rotates automatically. Dodge-only stages suppress firing, leaving nine distinct movement outcomes.
3. The game applies both sides' actions. The environment returns the next observation, reward, termination and truncation flags, and diagnostic information. The [training entry point](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/train.py) uses REINFORCE. Its defaults include a 128-unit hidden size, learning rate 0.0005 and discount factor 0.99. The archive includes PPO lessons, but no recorded Arena Fighter comparison between PPO and REINFORCE.
4. For self-play, a saved policy provides opponent controls through the bot strategy interface. Its weights stay fixed while the learner trains. For [live visualization](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/visualize.py), a separate client joins through the normal game connection and converts network snapshots to policy inputs.

Separating the trainer dependency from the server also solved a concrete deployment problem. The game image had tried to install a Git-based training dependency without Git installed. Moving it into an optional dependency group let the game build independently.

## What the experiments taught us

### 1. The input layout is part of the model

The [encoder](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/observation.py) sorts projectiles by distance and pads unused slots with zeros. For one opponent, the two saved model families expect the following layouts.

| Input group | Original | Evaluation branch |
| --- | ---: | ---: |
| Own position and gun angle | 3 | 3 |
| Own velocity | 0 | 2 |
| Opponent position relative to the learner, distance, bearing and gun angle | 5 | 5 |
| Projectile relative position, velocity and presence | 10 × 5 | 15 × 5 |
| Tick and four round phases | 5 | 5 |
| **Total** | **63** | **90** |

Projectile velocity was available to the headless learner before the live adapter received it. Frozen opponents also initially received zero-filled projectile features. Those two gaps were fixed separately. A network can accept the correct input width while receiving the wrong information.

**Carry forward.** Save the encoder version, field order, units, scaling, slot counts and action mapping with the weights. Use one recorded room state to check that headless training, opponent inference and the network adapter produce matching features for the same fighter. Include moving projectiles and empty slots. Reject mismatched layouts early.

### 2. A wall penalty can dominate the objective

Corner camping motivated a corner penalty, then a penalty near any wall. In the later [reward implementation](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/rewards.py), a positive score delta earns one unit per point and a negative delta costs two. The wall cost falls linearly from 0.2 per step at the edge to zero at 15% of the arena width.

At 60 steps per second, a constant half-strength penalty costs **6 reward units in one second**, the same magnitude as three separate one-point losses. This is a calculation from the defaults. It shows why a large negative return can reflect positioning even when few bullets connect. The logs do not establish whether camping decreased.

The evaluation branch also calculated incoming danger from relative motion, time to impact and closest approach. One option charges for remaining at risk. Another uses the change in risk, scaled by the potential coefficient and discount. The combined option uses both. A projectile can disappear because it hit the player, so a drop in risk alone is ambiguous.

**Carry forward.** Report score, wall cost, threat cost and potential reward separately. Test the components on a collision, a genuine dodge and a harmless pass. Compare actual boundary time, incoming threats and damage before attributing a behaviour change to shaping.

### 3. A curriculum needs a test for each skill

The four-stage run progressed after 200 episodes in each scenario. Moving-shooter evaluation returned zero, yet we do not know how many dangerous shots reached the learner. The learner could not shoot in those stages. A positive combat reward threshold is a poor test of a purely defensive skill.

An improved assessment would start each trial with a known incoming trajectory. Replay it with an idle fighter to verify that it would connect. Then measure how often the policy avoids those same shots, split by approach angle, speed and starting position. Report the number of trials and threats alongside the success rate. After combat training, rerun the same dodge cases to check whether the skill survived.

Self-play needs a separate check. Playing a frozen copy may reward exploiting that specific opponent. Keep fixed heuristic opponents and earlier checkpoints in the evaluation set so improvements can be tested outside the latest pairing.

### 4. Score changes cannot identify every hit

The [evaluator](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/evaluate.py) derived landed and received hits from net score changes. It tracked dangerous projectile IDs and used disappearing threats plus score losses to infer collisions. A threat that stopped being dangerous without an inferred collision could count as a dodge.

| What actually happened | Net score change | What a score-only observer misses |
| --- | ---: | --- |
| The fighter scored and took a hit in the same tick | 0 | Both events |
| The fighter was struck again during recovery | 0 | A real contact that awarded no points |
| Two shots hit a newly vulnerable fighter in the same tick | −1 | The second contact |
| The fighter dodged an incoming shot | 0 | Whether movement prevented an otherwise certain hit |

The first ambiguity existed in the original game. The December rules add two seconds of freeze and a further second of scoring immunity. Repeat impacts consume the projectile without restarting protection. Movement resumes before scoring eligibility. The old observation layout exposes neither timer. The evaluation branch also changed the default fire interval from 0.5 to 0.625 seconds, so even shot exposure can differ across versions.

**Carry forward.** Track projectile ID, shooter, target, impact time and awarded points separately. The merged game's `hit_count` and `scoring_hits` counters can cross-check aggregate events. Exact attribution still needs the collision record. Test trades, self-hits, repeat contacts and the first eligible tick after recovery. Report freeze time separately from voluntary inactivity.

## What would make the next result convincing?

The archived [comparison runner](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/experiment.py) and [debug replay](https://github.com/ashwin133/Arena-Fighter/blob/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training/debug_replay.py) offer useful starting points. A first comparison could ask whether a learned policy avoids more verified threats than idle, random and simple scripted movement on held-out trajectories.

- **Before training**, define the primary metric and acceptable trade-offs. For combat, pair dodge rate and hits taken per active minute with score differential and scoring hits per minute. A fighter that never engages should be easy to identify.
- **During training**, change one factor at a time. Match total simulation steps across variants, keep training and evaluation seeds separate, and verify that different seeds actually generate different encounters.
- **After training**, report variation across independent training runs. Preserve per-episode data and replay examples of both successful and failed attempts. Check transfer to combat and live observation parity before selecting a model.

For each run, save the question, commit, dependency versions, combat settings, encoder and action versions, reward coefficients, opponent identity, seed lists, step budget, checkpoint hash, raw measurements and conclusion together. Record what would change the conclusion.

**Open questions.** Did the policy learn evasive movement or simply see fewer threats? Would ordering shots by time to impact improve on nearest-first ordering? Does staged practice outperform direct training at equal cost? Does another algorithm help once the environment and measurements are held fixed? The archived results leave all four questions open.
