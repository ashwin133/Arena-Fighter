"""Reward computation for ArenaEnv.

The ScoreSystem awards shooter +1 / target -1 per hit. We mirror that signal
directly: the RL agent's reward each tick is the change in its score since
the previous tick, scaled so that a kill is worth more than being hit.
"""

KILL_REWARD = 1.0
HIT_PENALTY_SCALE = 0.5


def compute_step_reward(prev_score: int, curr_score: int) -> float:
    """Reward derived from the per-tick change in the agent's score.

    Score deltas come from ScoreSystem.apply_hit:
      +1 when the agent hits another player
      -1 when the agent is hit

    Positive deltas are scaled by KILL_REWARD; negative deltas (being hit)
    are amplified by HIT_PENALTY_SCALE to penalise recklessness slightly
    more than aggression rewards it.
    """
    delta = curr_score - prev_score
    if delta >= 0:
        return KILL_REWARD * float(delta)
    return -HIT_PENALTY_SCALE * float(-delta)
