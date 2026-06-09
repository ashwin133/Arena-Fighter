import pytest

from training.rewards import (
    HIT_PENALTY_SCALE,
    HIT_REWARD,
    SCORE_BOUNDARY_POTENTIAL_REWARD_POLICY,
    SCORE_BOUNDARY_REWARD_POLICY,
    SCORE_BOUNDARY_THREAT_POTENTIAL_REWARD_POLICY,
    SCORE_BOUNDARY_THREAT_REWARD_POLICY,
    compute_boundary_penalty,
    compute_reward_breakdown,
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


def test_score_boundary_reward_breakdown_includes_components():
    breakdown = compute_reward_breakdown(
        policy=SCORE_BOUNDARY_REWARD_POLICY,
        prev_score=0,
        curr_score=1,
        x=0.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
    )

    assert breakdown.score_reward == 1.0
    assert breakdown.boundary_penalty == -0.2
    assert breakdown.threat_penalty == 0.0
    assert breakdown.potential_reward == 0.0
    assert breakdown.total == 0.8
    assert breakdown.to_info()["policy"] == "score_boundary"
    assert breakdown.to_info()["total"] == 0.8


def test_unknown_reward_policy_raises():
    with pytest.raises(ValueError):
        compute_reward_breakdown(
            policy="unknown",
            prev_score=0,
            curr_score=0,
            x=500.0,
            y=500.0,
            arena_width=1000.0,
            arena_height=1000.0,
            boundary_zone_fraction=0.15,
            boundary_penalty_scale=0.2,
        )


def test_threat_policy_adds_direct_threat_penalty():
    breakdown = compute_reward_breakdown(
        policy=SCORE_BOUNDARY_THREAT_REWARD_POLICY,
        prev_score=0,
        curr_score=0,
        x=500.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
        threat_risk_before=0.0,
        threat_risk_after=0.5,
        threat_penalty_scale=0.2,
    )

    assert breakdown.threat_penalty == -0.1
    assert breakdown.total == -0.1


def test_potential_policy_rewards_reducing_threat_risk():
    breakdown = compute_reward_breakdown(
        policy=SCORE_BOUNDARY_POTENTIAL_REWARD_POLICY,
        prev_score=0,
        curr_score=0,
        x=500.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
        threat_risk_before=0.8,
        threat_risk_after=0.2,
        potential_shaping_scale=0.5,
        potential_gamma=1.0,
    )

    assert breakdown.potential_reward == pytest.approx(0.3)
    assert breakdown.total == pytest.approx(0.3)


def test_potential_policy_penalizes_increasing_threat_risk():
    breakdown = compute_reward_breakdown(
        policy=SCORE_BOUNDARY_POTENTIAL_REWARD_POLICY,
        prev_score=0,
        curr_score=0,
        x=500.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
        threat_risk_before=0.1,
        threat_risk_after=0.5,
        potential_shaping_scale=0.5,
        potential_gamma=1.0,
    )

    assert breakdown.potential_reward == pytest.approx(-0.2)
    assert breakdown.total == pytest.approx(-0.2)


def test_combined_policy_applies_threat_and_potential_components():
    breakdown = compute_reward_breakdown(
        policy=SCORE_BOUNDARY_THREAT_POTENTIAL_REWARD_POLICY,
        prev_score=0,
        curr_score=0,
        x=500.0,
        y=500.0,
        arena_width=1000.0,
        arena_height=1000.0,
        boundary_zone_fraction=0.15,
        boundary_penalty_scale=0.2,
        threat_risk_before=0.8,
        threat_risk_after=0.2,
        threat_penalty_scale=0.25,
        potential_shaping_scale=0.5,
        potential_gamma=1.0,
    )

    assert breakdown.threat_penalty == pytest.approx(-0.05)
    assert breakdown.potential_reward == pytest.approx(0.3)
    assert breakdown.total == pytest.approx(0.25)
