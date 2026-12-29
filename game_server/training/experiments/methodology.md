# How to run and read an experiment

[Experiment index](README.md) · [Copy the template](template/README.md)

## Before training

1. Write a prediction and decide what result would change your mind. Name the baseline, primary metric and one behaviour that must not regress.
2. Branch from the same model **and Adam state**. Change one factor. Record the commit, local adapters, environment, reward, seeds, budget and evaluation schedule in `config.json`.
3. Match starting layouts and action seeds across variants. Use a separate set to test the selected model. Inspect results on a second opponent before claiming transfer.

## What the numbers mean

In the main curriculum, every six ticks, the network assigns probabilities to 18 actions, pairing nine movement choices with firing or holding fire. Training samples an action. Greedy evaluation picks the most probable one.

After each game, [REINFORCE](../reinforce.py) works backwards to calculate the reward remaining after each decision, giving less weight to distant outcomes. Every ten games, it normalizes these returns together. Adam makes actions with above-average returns more likely in similar situations and actions with below-average returns less likely. A movement entropy bonus encourages exploration.

- **Training** uses sampled actions. Label the averaging window and restart it at task changes. Keep evaluation games out of the curve.
- **Evaluation** reports greedy and sampled play separately. Report the selected and final checkpoints. Use the actual completion flag because a final-tick hit still consumes the full time limit.
- **Combat** pays +1 per scoring hit and +0.1 per second. The first scoring hit taken, including a self-hit, ends the game at −10. Protected hits and misses earn zero. Survival means reaching 30 seconds unharmed. It does not measure wins.
- **Uncertainty** depends on both training seeds and test starts. Five hundred games on one policy measure variation across starts. For confirmation, repeat with independent training seeds, report the per-seed results and give uncertainty intervals. Treat single-seed findings as exploratory.

## What to keep

From the experiments directory, copy the template with `cp -R template 014-projectile-lifetime`. Choose the next available number and a descriptive name. Add its row to the index. Keep configuration, metric summaries, labelled graphs and a short replay together. Save raw logs, weights, optimizer state and the runner in a durable location. Link that location and verify a restart. Record failed experiments too.

The historical entries reconstruct settings from saved local runs. Past predictions summarize the rationale retrospectively. Write new predictions before training. Folder numbers stay fixed as the index changes. Source names in the JSON files refer to workspace folders outside Git. Missing settings are unknown. Earlier pilots and the later merged trainer can produce different results.

[Empirical Design in Reinforcement Learning](https://www.jmlr.org/papers/v25/23-0183.html) · [Reproducible computational research](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285)
