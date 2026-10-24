# RL Learning Path for Arena Fighter

This directory contains first-principles-to-mastery explanations for the six key
areas you need to understand to supervise the RL training pipeline.

## Topics (in recommended order)

| # | Topic | What you'll learn |
|---|-------|-------------------|
| 1 | [PPO](./01-ppo/explanation.md) | The core algorithm that trains the agent |
| 2 | [Observation & Action Spaces](./02-observation-action-spaces/explanation.md) | How the agent sees the game and controls its character |
| 3 | [Reward Shaping](./03-reward-shaping/explanation.md) | How to define "good behavior" for the agent |
| 4 | [Training Loop](./04-training-loop/explanation.md) | How episodes, rollouts, and updates fit together |
| 5 | [Neural Networks](./05-neural-networks/explanation.md) | The function approximators behind policy and value |
| 6 | [Gymnasium Env](./06-gymnasium-env/explanation.md) | The standard RL interface and how we use it |

## Running the code examples

Each topic has an `examples/` subdirectory with runnable Python scripts.

```bash
# Install dependencies (one-time)
pip install torch numpy gymnasium

# Run any example
cd learnings
python 01-ppo/examples/01_policy_gradient_basics.py
```

Examples are self-contained and heavily commented. They use simple environments
(like CartPole) so you can see results in seconds, then map the concepts to our
arena fighter.
