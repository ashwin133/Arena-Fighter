# RL experiment log

Append one entry per experiment. Record the starting checkpoint, the change, the evaluation set, the result and the next test. Keep greedy and sampled results separate. Include the graph and final replay.

## 001 · 2026-12-29 · One-on-one self-play

**Resume from 65,000.** It earned the highest greedy reward of the six checkpoints tested. The final video shows 70,000. The policy samples during training and picks its highest-probability action in greedy play. The hand-coded action planner was retired.

[Final greedy replay · 3 games at 1×](001-self-play/final-greedy.mp4) · [All evaluation metrics](001-self-play/metrics.csv)

![Training averages over 100 games and evaluations on 500 matched starts](001-self-play/progress.png)

| Greedy checkpoint | Seconds alive | Hits per game | Survived 30 s | Self-hit deaths | Mean reward |
|---|---:|---:|---:|---:|---:|
| 45,000 · start | 7.29 | 0.35 | 1.8% | 60.0% | −8.74 |
| 65,000 · selected | 19.95 | 1.30 | 32.2% | 31.2% | −3.49 |
| 70,000 · final | 19.21 | 1.14 | 30.0% | 39.0% | −3.94 |

**Setup.** After pursuit and two-bot combat, the learner faced a frozen greedy copy of itself from episode 45,000 for 25,000 games. Each scoring hit earned +1 and survival earned +0.1 per second. The first scoring hit taken ended the game with −10. Percentages use all 500 matched starts per checkpoint, including self-hits. Survival measures reaching the time limit.

**Findings.** All 195 self-hit deaths at 70,000 involved ricochets. In a separate run, a wall penalty raised the observed self-hit rate to 44.6%. A hand-coded planner improved survival but supplied the behaviour we want the network to learn. Its results are excluded above.

**Next test.** Add projectile lifetime as the only new input. Keep the opponent, seeds and rewards fixed. Compare greedy and sampled reward, survival and self-hits at the same checkpoints. The current observations already include wall distances and straight-line closest approach.

**Local recovery.** The workspace contains `playtests-50/duel-resume-001.zip` with the 45k, 65k and 70k policies, Adam states, custom 114-input environment, logs and resume driver. The stock training CLI cannot recreate this setup by itself. The ZIP stays outside Git.

<details>
<summary>Run settings</summary>

Arena Fighter `1bc7239` · rl-sandbox 0.5.0 · seed 42 · evaluation indices 100001–100500 · 60 Hz · six ticks per action · REINFORCE · two 128-unit hidden layers · 18 joint actions · 10 games per update · per-tick discount 0.999 · Adam 0.00025. Movement entropy continued the linear decay from 0.05 at 40k to 0.005 at 50k, then held at 0.005.

</details>
