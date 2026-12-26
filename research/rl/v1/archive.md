# Recovering RL v1

[Research index](../README.md) · [Retrospective](retrospective.md) · [Experiment log](experiments.md)

## Which version do I need?

These annotated tags point to the original commits. The links use full commit IDs so they also work if a branch moves. For the June experiments, start with the pipeline or evaluation snapshot. The December game includes later combat rules.

| Tag | Source branch and commit | Contents |
| --- | --- | --- |
| `archive/rl-v1-setup` | `feat/rl-setup` [5b855a3](https://github.com/ashwin133/Arena-Fighter/tree/5b855a33373a3e5da8d8bd7b6ce032c5dbba08da) | Original bot strategy work behind PR #12 |
| `archive/rl-v1-pipeline` | `docs/rl-training-plan` [84fee06](https://github.com/ashwin133/Arena-Fighter/tree/84fee066fdb23febff628bd44489219cfc7d1435/game_server/training) | PR #13 training, self-play and visualization before the new combat rules |
| `archive/rl-v1-evaluation` | `feat/rl-evaluation-roadmap` [ab83de0](https://github.com/ashwin133/Arena-Fighter/tree/ab83de01ec518b28473d0e92d3cb933552fba6b0/game_server/training) | Evaluation, 90-input observations, scenarios, curriculum, benchmarks, reports and replays |
| `archive/rl-v1-checkpoints` | `chore/rl-sandbox-v0.2.0` [0a71c19](https://github.com/ashwin133/Arena-Fighter/tree/0a71c192313d7ab6558e3fb078a6a70df91b30a7/game_server/models) | Five model files, learning materials and updated trainer dependency |
| `archive/rl-v1-training` | `master` [82dcb89](https://github.com/ashwin133/Arena-Fighter/tree/82dcb89394ac395d9bc9d365fcd85fc8761181d1) | Last merged game before this retrospective, including hit freeze and score protection |

The first two trees match the squash merges `9a9d4a0` and `0fded7f` respectively. The extra tags retain their individual development commits. The evaluation and checkpoint branches diverged. Checking out the checkpoint tag alone does not give you the curriculum code.

## Model inventory

All files are named `arenafighter-v0_best.pt`. The standalone file is in `game_server/models/`. The four stage folders are under `game_server/models/curriculum/20260610-200ep-fresh/`. The directory date is June 10 and the run log is dated June 11.

| Location | First layer, outputs × inputs | Intended use |
| --- | --- | --- |
| Standalone | 128 × 63 | Earlier one-opponent policy. Exact producing run is unconfirmed. |
| `01-dodge_static_shooter/` | 128 × 90 | After stationary-shooter practice |
| `02-dodge_moving_shooter/` | 128 × 90 | After moving-shooter practice |
| `03-combat_easy/` | 128 × 90 | After easy combat, also the frozen opponent for stage 4 |
| `04-self_play/` | 128 × 90 | After self-play |

The widths come from the serialized first-layer tensor metadata. The [checksum manifest](checkpoints.sha256) identifies each file by content. These checks establish file identity and input dimensions. They do not establish model quality, runtime compatibility or which episode produced the weights. The trainer writes a fixed filename after training, so the name alone cannot establish a best-performing episode.

## Recover and verify without changing your checkout

From the repository root on macOS, use a new empty temporary directory. The commands export the original model files, verify all five and export the matching curriculum source alongside them.

```sh
git fetch origin 'refs/tags/archive/rl-v1-*:refs/tags/archive/rl-v1-*'
git tag -n --list 'archive/rl-v1-*'
archive_dir="$(mktemp -d)"
git archive archive/rl-v1-evaluation | tar -x -C "$archive_dir"
git archive archive/rl-v1-checkpoints game_server/models | tar -x -C "$archive_dir"
manifest="$PWD/research/rl/v1/checkpoints.sha256"
(cd "$archive_dir" && shasum -a 256 -c "$manifest")
printf 'Recovered under %s\n' "$archive_dir"
```

For the standalone model, substitute `archive/rl-v1-pipeline` in the first export and use one opponent. Do not mix 63-input policies with the 90-input encoder. Keep historical outputs separate from any new run.

## Reproducibility limits

- The evaluation snapshot pins the optional Git dependency `demo-rl-1` at `v0.1.0`. The October snapshot records a switch to `rl-sandbox` at `v0.2.0` in August. Both use the Python namespace `rl_sandbox`. The snapshot that stores the files does not establish which library trained them.
- The repository tags preserve code, lockfiles and tracked assets. External Git dependencies, permissions and ignored experiment outputs are outside those snapshots. A training install requires Python 3.12, uv and access to the matching dependency.
- The archive does not contain an independent evaluation report for every checkpoint, complete random seeds, optimizer histories or a replay of each run. Restoring the files is reproducible. Repeating the historical numbers exactly remains unverified.
