import pytest

from training.rewards import (
    HIT_PENALTY_SCALE,
    HIT_REWARD,
    compute_boundary_penalty,
    compute_step_reward,
)


def test_no_change_yields_zero():
    assert compute_step_reward(prev_score=5, curr_score=5) == 0.0


def test_hit_yields_positive_reward():
    reward = compute_step_reward(prev_score=0, curr_score=1)
    assert reward == HIT_REWARD


def test_multiple_hits_scale_linearly():
    reward = compute_step_reward(prev_score=0, curr_score=3)
    assert reward == 3 * HIT_REWARD


def test_being_hit_yields_negative_reward():
    reward = compute_step_reward(prev_score=0, curr_score=-1)
    assert reward == -2.0


def test_being_hit_multiple_times_scales_linearly():
    reward = compute_step_reward(prev_score=2, curr_score=-1)
    # delta = -3, reward = -3 * HIT_PENALTY_SCALE
    assert HIT_PENALTY_SCALE == 2.0
    assert reward == -6.0


def test_boundary_penalty_is_zero_at_center():
    penalty = compute_boundary_penalty(
        x=500.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
    )
    assert penalty == 0.0


def test_boundary_penalty_is_maximum_at_corner():
    penalty = compute_boundary_penalty(
        x=0.0,
        y=0.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
    )
    assert penalty == -0.2


def test_boundary_penalty_is_maximum_at_side():
    penalty = compute_boundary_penalty(
        x=500.0,
        y=0.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
    )
    assert penalty == -0.2


def test_boundary_penalty_scales_with_boundary_proximity():
    penalty = compute_boundary_penalty(
        x=75.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
    )
    assert penalty == pytest.approx(-0.1)


def test_boundary_penalty_is_zero_outside_boundary_zone():
    penalty = compute_boundary_penalty(
        x=151.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
    )
    assert penalty == 0.0
