import pytest

from training.projectile_threat import analyze_projectile_threat


def test_direct_incoming_projectile_is_threat():
    threat = analyze_projectile_threat(
        projectile_id="p1",
        owner_id="bot-1",
        agent_x=0.0,
        agent_y=0.0,
        agent_vel_x=0.0,
        agent_vel_y=0.0,
        projectile_x=100.0,
        projectile_y=0.0,
        projectile_vel_x=-100.0,
        projectile_vel_y=0.0,
        hit_radius=10.0,
        horizon_seconds=2.0,
    )

    assert threat.incoming
    assert threat.is_threat
    assert threat.closest_approach_distance == pytest.approx(0.0)
    assert threat.time_to_impact == pytest.approx(0.9)
    assert threat.risk > 0.0


def test_projectile_moving_away_is_not_threat():
    threat = analyze_projectile_threat(
        projectile_id="p1",
        owner_id="bot-1",
        agent_x=0.0,
        agent_y=0.0,
        agent_vel_x=0.0,
        agent_vel_y=0.0,
        projectile_x=100.0,
        projectile_y=0.0,
        projectile_vel_x=100.0,
        projectile_vel_y=0.0,
        hit_radius=10.0,
        horizon_seconds=2.0,
    )

    assert not threat.incoming
    assert not threat.is_threat
    assert threat.time_to_impact is None
    assert threat.risk == 0.0


def test_perpendicular_near_miss_is_not_threat():
    threat = analyze_projectile_threat(
        projectile_id="p1",
        owner_id="bot-1",
        agent_x=0.0,
        agent_y=0.0,
        agent_vel_x=0.0,
        agent_vel_y=0.0,
        projectile_x=100.0,
        projectile_y=20.0,
        projectile_vel_x=-100.0,
        projectile_vel_y=0.0,
        hit_radius=10.0,
        horizon_seconds=2.0,
    )

    assert threat.incoming
    assert not threat.is_threat
    assert threat.closest_approach_distance == pytest.approx(20.0)
    assert threat.time_to_impact is None


def test_diagonal_hit_trajectory_is_threat():
    threat = analyze_projectile_threat(
        projectile_id="p1",
        owner_id="bot-1",
        agent_x=0.0,
        agent_y=0.0,
        agent_vel_x=0.0,
        agent_vel_y=0.0,
        projectile_x=100.0,
        projectile_y=100.0,
        projectile_vel_x=-100.0,
        projectile_vel_y=-100.0,
        hit_radius=10.0,
        horizon_seconds=2.0,
    )

    assert threat.is_threat
    assert threat.closest_approach_distance == pytest.approx(0.0)
    assert threat.time_to_impact is not None


def test_stationary_overlap_is_threat():
    threat = analyze_projectile_threat(
        projectile_id="p1",
        owner_id="bot-1",
        agent_x=0.0,
        agent_y=0.0,
        agent_vel_x=0.0,
        agent_vel_y=0.0,
        projectile_x=5.0,
        projectile_y=0.0,
        projectile_vel_x=0.0,
        projectile_vel_y=0.0,
        hit_radius=10.0,
        horizon_seconds=2.0,
    )

    assert threat.is_threat
    assert threat.time_to_impact == 0.0
    assert threat.risk == 1.0


def test_invalid_geometry_inputs_raise():
    with pytest.raises(ValueError):
        analyze_projectile_threat(
            projectile_id="p1",
            owner_id="bot-1",
            agent_x=0.0,
            agent_y=0.0,
            agent_vel_x=0.0,
            agent_vel_y=0.0,
            projectile_x=0.0,
            projectile_y=0.0,
            projectile_vel_x=0.0,
            projectile_vel_y=0.0,
            hit_radius=0.0,
            horizon_seconds=2.0,
        )
