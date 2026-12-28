import math

import gymnasium as gym
import numpy as np
import pytest

from training import DODGE_ENV_ID
from training.dodge_env import DodgeEnv
from training.scenario import ArenaScenario, Spawn


def test_reset_and_seed_reproduce_positions_and_noise():
    env = DodgeEnv(spawn_interval=0.1)

    def play(seed: int):
        obs, info = env.reset(seed=seed)
        assert info["tick"] == 0
        assert obs[12] == 1  # first projectile present after own and one bot slot
        for _ in range(12):
            env.step(4)
        return env.snapshot()

    first = play(42)
    assert len(first.projectiles) == 3
    assert first == play(42)
    assert first != play(43)


def test_target_current_position_once_and_leave_shot_in_flight():
    env = DodgeEnv(aim_std_degrees=0, spawn_interval=0.5)
    env.reset(seed=3)
    original = env.snapshot().projectiles[0]
    for _ in range(30):
        env.step(12)  # east with trigger held
    frame = env.snapshot()
    assert len(frame.players) == 1
    agent = frame.players[0]
    assert agent.x > 1000
    first, second = frame.projectiles
    assert (first.vx, first.vy) == (original.vx, original.vy)
    assert first.x != original.x
    assert second.owner_id == first.owner_id == "environment"
    assert second.id != first.id
    dx, dy = agent.x - second.x, agent.y - second.y
    assert math.hypot(dx, dy) == pytest.approx(600)
    assert (second.vx, second.vy) == pytest.approx((800 * dx / 600, 800 * dy / 600))


@pytest.mark.parametrize("sigma", [4, 10])
def test_launch_error_has_configured_gaussian_spread_in_degrees(sigma):
    env = DodgeEnv(aim_std_degrees=sigma, projectile_speed=500)
    errors = []
    for seed in range(1000):
        env.reset(seed=seed)
        shot = env.snapshot().projectiles[0]
        assert math.hypot(shot.vx, shot.vy) == pytest.approx(500)
        target = math.atan2(1000 - shot.y, 1000 - shot.x)
        actual = math.atan2(shot.vy, shot.vx)
        errors.append(math.degrees(math.remainder(actual - target, math.tau)))
    assert np.mean(errors) == pytest.approx(0, abs=0.1 * sigma)
    assert np.std(errors) == pytest.approx(sigma, rel=0.1)


@pytest.mark.parametrize("x,y", [(0, 0), (2000, 0), (0, 2000), (2000, 2000)])
def test_spawn_circle_respects_walls(x, y):
    layout = ArenaScenario(name="edge", agent=Spawn(x=x, y=y))
    env = DodgeEnv(spawn_distance=400)
    for seed in range(20):
        env.reset(seed=seed, options={"scenario": layout})
        shot = env.snapshot().projectiles[0]
        assert 20 <= shot.x <= 1980 and 20 <= shot.y <= 1980
        assert math.hypot(shot.x - x, shot.y - y) == pytest.approx(400)


def test_first_hit_ends_episode_and_beats_survival():
    # Three stationary spawn ticks plus four 13.33-unit steps to collision.
    env = DodgeEnv(spawn_distance=100, aim_std_degrees=0, duration_seconds=7 / 60)
    env.reset(seed=1)
    for _ in range(6):
        assert env.step(0)[1:4] == (0.01, False, False)
    _, reward, terminated, truncated, info = env.step(0)
    assert (reward, terminated, truncated) == (-1, True, False)
    assert info["task_outcome"] == "hit"


def test_survival_has_bonus_and_no_final_spawn():
    with gym.make(DODGE_ENV_ID, duration_seconds=0.5) as env:
        env.reset(seed=1)
        for _ in range(29):
            assert env.step(0)[1:4] == (0.01, False, False)
        obs, reward, terminated, truncated, info = env.step(0)
        assert (reward, terminated, truncated) == (1.01, True, False)
        assert info["task_outcome"] == "survived"
        assert obs[-5] == 1
        assert len(env.get_wrapper_attr("snapshot")().projectiles) == 1


@pytest.mark.parametrize(
    "settings",
    [
        {"spawn_interval": 0.001},
        {"aim_std_degrees": -1},
        {"spawn_distance": 50},
        {"spawn_distance": 999},
        {"duration_seconds": 0},
        {"projectile_speed": 0},
    ],
)
def test_invalid_launch_settings(settings):
    with pytest.raises(ValueError):
        DodgeEnv(**settings)
