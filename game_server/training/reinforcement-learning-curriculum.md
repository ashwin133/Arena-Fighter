# Reinforcement Learning Curriculum

The curriculum covers corner practice, matches and three dodge drills. Their order here does not prescribe a training sequence. Each can start with fresh weights or a compatible checkpoint.

Run the commands from `game_server`. See the [pipeline guide](README.md) for the trainer, recording format and viewer.

| Activity | Objective | What to measure |
|---|---|---|
| Corner practice | Escape before being hit | Escape rate, time to escape and hits |
| Normal gameplay | Outscore opponents | Win rate, score difference and hits taken |
| Straight dodge | Evade periodic fire | Survival time and completion rate |
| Homing dodge | Evade shots with limited steering | Completion rate by turn rate |
| Pursuit | Escape one persistent projectile | Survival time and time near walls |

## 1. Corner practice

The agent starts at (50, 50). Two bots start at (300, 50) and (50, 300). The learner must get at least 500 units from the top-left origin before a hit. This measures radial distance. Moving along a wall can also succeed.

```sh
uv run --locked --group training poe train --scenario corner --task escape-corner \
  --episodes 500 --max-opponents 2 --output-dir models/corner
```

| Parameter | Default for this drill | Effect |
|---|---|---|
| `--scenario` | `corner` in the example | Preset or [JSON layout](README.md#starting-layouts-and-tasks) with positions and initial gun angles in radians |
| `--task` | `escape-corner` in the example | Omit to play a regular match from the layout |
| `--difficulty` | `easy` | Heuristic profile for both bots |
| `EscapeCorner.distance` | 500 units | Required distance from (0, 0), configured in Python |
| `EscapeCorner.max_ticks` | 300 ticks | Five seconds at 60 Hz, configured in Python |

Each step earns the change in radius divided by the target distance. Escape adds +1. A hit gives −1 on that tick and ends the drill even on a simultaneous escape. The time cap truncates the episode. A shorter round can end it sooner.

## 2. Normal gameplay

The learner plays a full match using movement and fire. The following example uses two bots so the checkpoint shape matches the other examples.

```sh
uv run --locked --group training poe train --episodes 500 --max-opponents 2 \
  --difficulty easy --round-length-seconds 30 --output-dir models/match
```

| Parameter | CLI default | Effect |
|---|---|---|
| `--max-opponents` | 1 without a layout | Number of bots and observation slots. With a layout, the layout fixes the bot count. |
| `--difficulty` | `easy` | Choose `easy`, `medium` or `hard` |
| `--opponent-model` | Unset | Use a fixed checkpoint for all opponents |
| `--round-length-seconds` | 30 | Round timer |
| `--scenario` | Unset | Optional starting layout |
| `TrainingConfig.boundary_zone_fraction` | 0.15 | Wall penalty zone as a fraction of the shorter dimension, configured in Python |
| `TrainingConfig.boundary_penalty_scale` | 0.2 | Maximum wall penalty per tick, configured in Python |

A net score gain earns +1 per point. A net loss costs 2 per point. The wall penalty scales linearly from zero at the edge of the zone to −0.2 at the wall. Protected hits do not change score. Use actual match scores alongside training reward.

## 3. Straight dodge

The agent starts in the centre without bots. It sees the first shot at reset. Each later shot starts at a random valid point around the agent and aims at the agent's current position with a fresh Gaussian angular error. After launch, only game physics changes the trajectory. Shots can rebound.

```sh
uv run --locked --group training poe train --task dodge --episodes 500 \
  --max-opponents 2 --spawn-interval 0.5 --spawn-distance 600 \
  --projectile-speed 800 --aim-std-degrees 10 --round-length-seconds 10 \
  --record-every 100 --diagnostics --output-dir models/dodge
```

| Parameter | Default | Effect |
|---|---|---|
| `--spawn-interval` | 0.5 s | Seconds between shots, rounded to the nearest tick. Minimum one tick. |
| `--spawn-distance` | 600 units | Distance from the learner at launch. Above 50 and at most 980 in the default arena. |
| `--projectile-speed` | 800 units/s | Initial speed. At 600 units the shot travels to the original target in about 0.75 s plus spawn delay. |
| `--aim-std-degrees` | 10° | Standard deviation around direct aim. Zero gives exact targeting. Larger values create more near misses. |
| `--round-length-seconds` | 10 s | Survival objective, called `duration_seconds` in Python |
| `--max-opponents` | 1 | Empty observation slots reserved for later matches. No bots spawn. |

Safe ticks earn +0.01. Surviving the full duration adds +1. A hit ends the episode with −1 for that tick, including on the last tick. The default maximum return is 7. The policy still selects among 18 actions, but the drill ignores fire commands. The viewer displays the policy's original selection.

## 4. Homing dodge

```sh
uv run --locked --group training poe train --task homing-dodge --episodes 500 \
  --max-opponents 2 --max-turn-rate 0.5 --action-repeat 6 --output-dir models/homing
```

The same periodic launcher, centre start and survival rewards apply. Once the launch delay ends, each projectile turns towards the agent by at most 0.5 radians per second, preserving speed. The agent chooses movement every six ticks (0.1 seconds).

Optional `--danger-weight 0.1` adds `weight × (previous danger − γ × current danger)`. The default weight is zero. Danger takes the worst predicted approach over the next second, assuming constant relative velocity. Risk falls linearly with time and with clearance up to 100 units. Receding shots and terminal states have zero risk.

## 5. Pursuit

```sh
uv run --locked --group training poe train --task pursuit --episodes 500 \
  --max-opponents 2 --projectile-speed 400 --wall-penalty 0.005 --output-dir models/pursuit
```

One shot starts 600 units away and immediately tracks the agent at 400 units/s. It turns freely every tick without launch noise, expiry or bouncing. The agent starts at a random valid position and chooses movement every six ticks. Use `--no-random-start` for the centre.

In addition to survival, each nonterminal tick costs up to 0.005 per axis. The cost rises linearly from zero at one sixth of the arena dimension to the full weight at the boundary. Corners combine both axes. Set `--wall-penalty 0` for survival alone.

All three presets accept `--spawn-distance`, `--projectile-speed`, `--round-length-seconds`, `--action-repeat`, `--random-start` and `--no-random-start`. Straight dodge defaults to one tick per decision. All use the same ten-second horizon. [Python examples and tick sequence](README.md#dodge-presets).

## Comparing activities

- Use a separate output directory per run. Pass `--init-model path/to/arenafighter-v0_best.pt` to load weights. Keep opponent slots and hidden size consistent. The examples use two slots and the default hidden size of 128.
- `--record-every 100 --diagnostics` captures every hundredth training game with policy probabilities. Add `--record-evaluations` for separate greedy evaluation games.
- Compare results on the same activity and settings. Rewards have different scales. Check whether practice improves normal gameplay against the same opponents before choosing a sequence.
