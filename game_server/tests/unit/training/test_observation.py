import math

import numpy as np
import pytest

from app.room.round_phase import RoundPhase
from training.observation import (
    GLOBAL_FEATURES,
    OWN_FEATURES,
    PER_OPPONENT_FEATURES,
    PER_PROJECTILE_FEATURES,
    ObservationBuilder,
)


def _builder(
    max_opponents: int = 2,
    max_projectiles: int = 3,
    arena_width: float = 100.0,
    arena_height: float = 100.0,
    max_ticks_per_episode: int = 1000,
    max_projectile_speed: float = 100.0,
    max_player_speed: float = 100.0,
) -> ObservationBuilder:
    return ObservationBuilder(
        max_opponents=max_opponents,
        max_projectiles=max_projectiles,
        arena_width=arena_width,
        arena_height=arena_height,
        max_ticks_per_episode=max_ticks_per_episode,
        max_projectile_speed=max_projectile_speed,
        max_player_speed=max_player_speed,
    )


def test_obs_dim_matches_formula():
    b = _builder(max_opponents=5, max_projectiles=15)
    expected = (
        OWN_FEATURES
        + 5 * PER_OPPONENT_FEATURES
        + 15 * PER_PROJECTILE_FEATURES
        + GLOBAL_FEATURES
    )
    assert b.obs_dim == expected
    assert expected == 110  # 5 opponents + 15 projectiles + own velocity + globals


def test_zero_opponents_zero_projectiles_zero_padded():
    b = _builder()
    obs = b.build(
        own_x=50.0,
        own_y=50.0,
        own_gun_angle=0.0,
        opponents=[],
        projectiles=[],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    # Own state filled, then padding
    assert obs.shape == (b.obs_dim,)
    # Opponent slots are zero
    for i in range(2 * PER_OPPONENT_FEATURES):
        assert obs[OWN_FEATURES + i] == 0.0
    # Projectile slots are zero
    proj_start = OWN_FEATURES + 2 * PER_OPPONENT_FEATURES
    for i in range(3 * PER_PROJECTILE_FEATURES):
        assert obs[proj_start + i] == 0.0


def test_own_state_is_normalized():
    b = _builder(arena_width=200.0, arena_height=100.0)
    obs = b.build(
        own_x=100.0,
        own_y=50.0,
        own_gun_angle=math.pi,
        own_vel_x=50.0,
        own_vel_y=-25.0,
        opponents=[],
        projectiles=[],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    assert math.isclose(obs[0], 0.5)
    assert math.isclose(obs[1], 0.5)
    assert math.isclose(obs[2], 0.5)
    assert math.isclose(obs[3], 0.5)
    assert math.isclose(obs[4], -0.25)


def test_own_velocity_is_clamped_to_unit_range():
    b = _builder(max_player_speed=100.0)
    obs = b.build(
        own_x=0.0,
        own_y=0.0,
        own_gun_angle=0.0,
        own_vel_x=999.0,
        own_vel_y=-999.0,
        opponents=[],
        projectiles=[],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    assert obs[3] == 1.0
    assert obs[4] == -1.0


def test_phase_one_hot():
    b = _builder()
    for phase, idx in [
        (RoundPhase.WAITING, 0),
        (RoundPhase.ACTIVE, 1),
        (RoundPhase.ROUND_END, 2),
        (RoundPhase.COUNTDOWN, 3),
    ]:
        obs = b.build(
            own_x=0.0,
            own_y=0.0,
            own_gun_angle=0.0,
            opponents=[],
            projectiles=[],
            tick=0,
            phase=phase,
        )
        phase_start = b.obs_dim - 4
        one_hot = obs[phase_start:].tolist()
        assert one_hot.count(1.0) == 1
        assert one_hot[idx] == 1.0


def test_normalized_tick_clamped_to_one():
    b = _builder(max_ticks_per_episode=100)
    obs = b.build(
        own_x=0.0,
        own_y=0.0,
        own_gun_angle=0.0,
        opponents=[],
        projectiles=[],
        tick=99999,
        phase=RoundPhase.ACTIVE,
    )
    tick_idx = b.obs_dim - 5
    assert obs[tick_idx] == 1.0


def test_projectiles_sorted_by_distance_nearest_first():
    b = _builder(max_opponents=0, max_projectiles=2)
    # Three projectiles at distances 50, 10, 30 — nearest first should be 10, 30
    obs = b.build(
        own_x=0.0,
        own_y=0.0,
        own_gun_angle=0.0,
        opponents=[],
        projectiles=[
            (50.0, 0.0, 0.0, 0.0),
            (10.0, 0.0, 0.0, 0.0),
            (30.0, 0.0, 0.0, 0.0),
        ],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    proj_start = OWN_FEATURES
    first_dx = obs[proj_start + 0] * math.hypot(b._arena_w, b._arena_h)
    second_dx = obs[proj_start + PER_PROJECTILE_FEATURES + 0] * math.hypot(
        b._arena_w, b._arena_h
    )
    assert math.isclose(first_dx, 10.0, abs_tol=1e-3)
    assert math.isclose(second_dx, 30.0, abs_tol=1e-3)


def test_projectile_present_flag_set():
    b = _builder(max_opponents=0, max_projectiles=2)
    obs = b.build(
        own_x=0.0,
        own_y=0.0,
        own_gun_angle=0.0,
        opponents=[],
        projectiles=[(10.0, 0.0, 5.0, 0.0)],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    # Present flag is the 5th feature of each projectile slot (index 4)
    proj_start = OWN_FEATURES
    assert obs[proj_start + 4] == 1.0
    # Second slot is padding -> present=0
    assert obs[proj_start + PER_PROJECTILE_FEATURES + 4] == 0.0


def test_opponent_relative_and_absolute_features():
    b = _builder(max_opponents=1, max_projectiles=0, arena_width=100, arena_height=100)
    obs = b.build(
        own_x=10.0,
        own_y=10.0,
        own_gun_angle=0.0,
        opponents=[(40.0, 50.0, math.pi)],
        projectiles=[],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    diag = math.hypot(100.0, 100.0)
    # rel_dx, rel_dy (compare with float32 tolerance)
    assert math.isclose(float(obs[OWN_FEATURES + 0]), 30.0 / diag, rel_tol=1e-6)
    assert math.isclose(float(obs[OWN_FEATURES + 1]), 40.0 / diag, rel_tol=1e-6)
    # distance
    assert math.isclose(float(obs[OWN_FEATURES + 2]), 50.0 / diag, rel_tol=1e-6)
    # opponent gun_angle / 2pi
    assert math.isclose(float(obs[OWN_FEATURES + 4]), 0.5, rel_tol=1e-6)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_opponents": -1},
        {"arena_width": 0},
        {"arena_height": -1},
        {"max_ticks_per_episode": 0},
        {"max_projectile_speed": 0},
        {"max_player_speed": 0},
    ],
)
def test_invalid_construction_raises(kwargs):
    base = dict(
        max_opponents=2,
        max_projectiles=2,
        arena_width=100.0,
        arena_height=100.0,
        max_ticks_per_episode=100,
        max_projectile_speed=100.0,
        max_player_speed=100.0,
    )
    base.update(kwargs)
    with pytest.raises(ValueError):
        ObservationBuilder(**base)


def test_dtype_is_float32():
    b = _builder()
    obs = b.build(
        own_x=0.0,
        own_y=0.0,
        own_gun_angle=0.0,
        opponents=[],
        projectiles=[],
        tick=0,
        phase=RoundPhase.ACTIVE,
    )
    assert obs.dtype == np.float32
