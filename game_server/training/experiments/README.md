# RL experiment log

**Current baseline** · [65k self-play policy](001-self-play/README.md) · [Full curriculum graph](001-self-play/curriculum.png) · [Final greedy replay](001-self-play/final-greedy.mp4)

**Next question** · Does knowing when a bullet expires reduce self-hits? Keep the 45k opponent, seed set and reward fixed. Add lifetime alone.

[Methodology](methodology.md) · [New entry template](template/README.md) · [Configuration template](template/config.json)

Read in training order below. The numbers identify records. The side experiments do not add episodes to the [70,000-game curriculum](001-self-play/README.md).

## Learning to dodge

| Experiment | Finding | Decision |
|---|---|---|
| [000 · Direct training against bots](000-direct-training/README.md) | Neither direct run met the target. | Split into drills |
| [004 · Corner escape and first dodge drill](004-first-drills/README.md) | Corner escape improved. Dodge time did not. | Keep as diagnostics |
| [005 · Dodge rewards and action repetition](005-dodge-rewards/README.md) | A fixed direction matched the best mixed-angle score. | Keep a simple control |
| [006 · Batching REINFORCE updates](006-batch-training/README.md) | Ten-game updates helped most with danger shaping. | Use batches |
| [007 · Pursuit observations and rewards](007-pursuit-inputs/README.md) | Wall inputs helped greedy play, wall cost hurt it. | Measure both modes |
| [008 · Movement exploration](008-exploration/README.md) | Exploration helped early and the gap narrowed later. | Revisit the bonus |
| [009 · Changing bullet patterns](009-bullet-patterns/README.md) | Transfer varied by shot type. | Test each pattern |

## Fighting two bots

| Experiment | Finding | Decision |
|---|---|---|
| [010 · Combat against two medium bots](010-combat/README.md) | Greedy scoring improved, sampled survival lagged. | Test exploration |
| [011 · Decaying the movement bonus](011-entropy-decay/README.md) | Decay raised greedy completion from 23% to 52%. | Continue decay branch |
| [012 · Longer combat training](012-longer-training/README.md) | Greedy reward peaked before the final model. | Save intermediate models |
| [013 · Entropy and learning rate](013-combat-tuning/README.md) | Both changes improved final greedy reward. | Repeat across seeds |

## One-on-one self-play

| Experiment | Finding | Decision |
|---|---|---|
| [001 · From pursuit to self-play](001-self-play/README.md) | 65k earned the highest tested greedy reward. | Resume here |
| [002 · Wall penalty and ricochets](002-wall-penalty/README.md) | A stronger penalty failed to reduce greedy self-hits. | Reject |
| [003 · Predictive movement and spacing](003-planner/README.md) | Rules explained most of the gain. | Retire planner |
| [014 · One second between shots](014-firing-cooldown/README.md) | The final agent lived longer and had fewer self-hit deaths. Full-round survival was similar. | Keep both policies |
