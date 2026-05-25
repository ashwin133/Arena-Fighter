from training.rewards import (
    HIT_PENALTY_SCALE,
    KILL_REWARD,
    compute_step_reward,
)


def test_no_change_yields_zero():
    assert compute_step_reward(prev_score=5, curr_score=5) == 0.0


def test_kill_yields_positive_reward():
    reward = compute_step_reward(prev_score=0, curr_score=1)
    assert reward == KILL_REWARD


def test_multiple_kills_scale_linearly():
    reward = compute_step_reward(prev_score=0, curr_score=3)
    assert reward == 3 * KILL_REWARD


def test_being_hit_yields_negative_reward():
    reward = compute_step_reward(prev_score=0, curr_score=-1)
    assert reward == -HIT_PENALTY_SCALE


def test_being_hit_multiple_times_scales_linearly():
    reward = compute_step_reward(prev_score=2, curr_score=-1)
    # delta = -3, reward = -3 * HIT_PENALTY_SCALE
    assert reward == -3 * HIT_PENALTY_SCALE
