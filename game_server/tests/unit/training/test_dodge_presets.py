import math

import pytest

from training.dodge import (
    DangerPenalty,
    DodgeEnv,
    HomingGuidance,
    PeriodicSpawner,
    SingleSpawner,
    StraightGuidance,
    SurvivalReward,
    WallPenalty,
    dodge_practice,
    homing_practice,
    pursuit_practice,
)


def test_straight_preset_preserves_default_drill():
    default = DodgeEnv()
    preset = dodge_practice()
    for env in (default, preset):
        env.reset(seed=21)
        for _ in range(30):
            env.step(0)
    assert default.snapshot() == preset.snapshot()
    assert len(preset.snapshot().projectiles) == 2


def test_homing_turn_is_limited_per_active_tick():
    env = homing_practice(aim_std_degrees=90, action_repeat=1)
    env.reset(seed=12)
    shot = env.snapshot().projectiles[0]
    for _ in range(3):
        env.step(0)
        assert env.snapshot().projectiles[0].vx == shot.vx
    env.step(0)
    turned = env.snapshot().projectiles[0]
    delta = math.atan2(turned.vy, turned.vx) - math.atan2(shot.vy, shot.vx)
    assert abs(math.remainder(delta, math.tau)) == pytest.approx(0.5 / 60)
    assert math.hypot(turned.vx, turned.vy) == pytest.approx(800)


def test_pursuit_tracks_current_position_and_repeats_seeded_start():
    env = pursuit_practice(action_repeat=1)
    env.reset(seed=7)
    start = env.snapshot()
    env.reset(seed=7)
    assert env.snapshot() == start
    env.reset(seed=8)
    assert env.snapshot().players != start.players
    for _ in range(36):
        old = env.snapshot()
        env.step(4)
        (shot,) = env.snapshot().projectiles
        x = old.players[0].x - old.projectiles[0].x
        y = old.players[0].y - old.projectiles[0].y
        assert shot.vx == pytest.approx(400 * x / math.hypot(x, y))
        assert shot.vy == pytest.approx(400 * y / math.hypot(x, y))
        assert shot.x != old.projectiles[0].x


def test_single_straight_and_custom_reward_stop_mid_repeat():
    env = DodgeEnv(
        spawner=SingleSpawner(),
        guidance=StraightGuidance(),
        rewards=[SurvivalReward(per_tick=2, completion=3)],
        action_repeat=6,
        gamma=0.5,
        duration_seconds=3 / 60,
    )
    env.reset(seed=4)
    _, reward, done, truncated, info = env.step(0)
    assert done and not truncated
    assert info["ticks_elapsed"] == 3
    assert reward == 2 + 1 + 5 / 4
    assert sum(info["reward_components"].values()) == reward


def test_wall_penalty_stacks_at_corner():
    from training.scenario import ArenaScenario, Spawn

    env = DodgeEnv(rewards=[SurvivalReward(), WallPenalty()])
    env.reset(
        options={"scenario": ArenaScenario(name="corner", agent=Spawn(x=100, y=100))}
    )
    _, reward, _, _, info = env.step(0)
    assert info["reward_components"]["wall"] == pytest.approx(-0.007)
    assert reward == pytest.approx(0.003)


def test_danger_resets_between_episodes():
    env = DodgeEnv(
        spawner=PeriodicSpawner(aim_std_degrees=0),
        guidance=HomingGuidance(),
        rewards=[SurvivalReward(), DangerPenalty()],
    )

    def first():
        env.reset(seed=4)
        return env.step(0)[4]["reward_components"]["danger"]

    adjustment = first()
    assert adjustment != 0
    for _ in range(20):
        env.step(0)
    assert first() == adjustment


@pytest.mark.parametrize(
    "options",
    [
        {"action_repeat": 0},
        {"gamma": 1.1},
        {"spawner": SingleSpawner(), "spawn_interval": 1},
        {"rewards": [WallPenalty(), WallPenalty()]},
    ],
)
def test_reject_invalid_combinations(options):
    with pytest.raises(ValueError):
        DodgeEnv(**options)


def test_single_shot_has_no_spawn_delay_expiry_or_ricochet():
    env = DodgeEnv(spawner=SingleSpawner(speed=400), guidance=StraightGuidance())
    env.reset(seed=4)
    (initial,) = env.snapshot().projectiles
    for _ in range(320):
        _, _, done, _, _ = env.step(4)
        assert not done
    (final,) = env.snapshot().projectiles
    assert final.id == initial.id
    assert final.x == pytest.approx(initial.x + initial.vx * 320 / 60)
    assert final.y == pytest.approx(initial.y + initial.vy * 320 / 60)


def test_hit_stops_repetition_without_another_launch():
    env = homing_practice(spawn_distance=100, aim_std_degrees=0, spawn_interval=7 / 60)
    env.reset(seed=5)
    env.step(0)
    _, reward, done, _, info = env.step(0)
    assert done and reward == -1
    assert info["ticks_elapsed"] == 1
    assert info["task_outcome"] == "hit"
    assert env.snapshot().tick == 7
    assert not env.snapshot().projectiles
