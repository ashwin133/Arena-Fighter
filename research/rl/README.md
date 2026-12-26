# Arena Fighter RL research

**V1 established that a learned policy could play in a live lobby.** We also trained against saved opponents and ran an 800-episode curriculum. We have no controlled result showing that one policy dodged better than a baseline while staying competitive. That is the main question left open.

| Start here | What you will find |
| --- | --- |
| [Retrospective](v1/retrospective.md) | How the bot worked, why we changed it, and where our measurements fell short |
| [Experiment log](v1/experiments.md) | Recorded rewards, evaluation results, settings and gaps in the evidence |
| [Archive and recovery](v1/archive.md) | Five Git tags, five model files, compatibility notes and recovery commands |
| [Learning materials](https://github.com/ashwin133/Arena-Fighter/tree/0a71c192313d7ab6558e3fb078a6a70df91b30a7/learnings) | PPO, observation and action spaces, reward design, training loops, neural networks and Gymnasium |

This archive covers work through the merge of [PR #15](https://github.com/ashwin133/Arena-Fighter/pull/15). The evaluation tools and saved weights lived on separate branches. The archive keeps those histories separate and leaves the game and training code in place. No V2 algorithm, model or training target has been selected.
