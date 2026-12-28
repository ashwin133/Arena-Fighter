from math import hypot, pi

import numpy as np
import pytest

from app.game_objects.projectile import Projectile
from training.arena_env import ArenaEnv
from training.config import TrainingConfig
from training.scenario import ArenaScenario, Spawn, corner_spawn
from training.tasks import EscapeCorner


def test_layout_is_visible_before_first_action_and_only_for_one_reset():
    env = ArenaEnv(scenario=corner_spawn())
    custom = ArenaScenario(
        name="angles",
        agent=Spawn(x=100, y=200, gun_angle=pi),
        opponents=(Spawn(x=600, y=200, gun_angle=pi / 2), Spawn(x=300, y=800)),
    )
    obs, info = env.reset(options={"scenario": custom})
    assert info["tick"] == 0
    np.testing.assert_allclose(obs[:3], [0.05, 0.1, 0.5])
    assert obs[7] == 0.25
    assert [(p.x, p.y) for p in env.snapshot().players] == [
        (100, 200),
        (600, 200),
        (300, 800),
    ]
    env.reset()
    assert env.snapshot().players[0].x == 50


def test_same_layout_can_use_match_rewards_or_escape_progress():
    match = ArenaEnv(scenario=corner_spawn())
    drill = ArenaEnv(scenario=corner_spawn(), task=EscapeCorner())
    match.reset()
    drill.reset()
    assert match.snapshot() == drill.snapshot()
    _, match_reward, *_ = match.step(4)
    _, drill_reward, terminated, truncated, _ = drill.step(4)
    assert match.snapshot() == drill.snapshot()
    agent = drill.snapshot().players[0]
    assert match_reward < 0
    assert drill_reward == pytest.approx(
        (hypot(agent.x, agent.y) - hypot(50, 50)) / 500
    )
    assert drill_reward > 0
    assert not terminated and not truncated


def test_escape_ends_immediately_and_reset_restores_start():
    task = EscapeCorner()
    env = ArenaEnv(scenario=corner_spawn(), task=task)
    env.reset()
    for _ in range(task.max_ticks):
        _, reward, terminated, truncated, info = env.step(4)  # southeast
        if terminated or truncated:
            break
    agent = env.snapshot().players[0]
    assert hypot(agent.x, agent.y) >= task.distance
    assert reward > 1
    assert terminated and not truncated
    assert info["task_outcome"] == "escaped"
    env.reset()
    assert env.step(0)[1:4] == (0.0, False, False)


def test_hit_takes_priority_over_escape_on_same_tick():
    env = ArenaEnv(scenario=corner_spawn(), task=EscapeCorner(distance=70.8))
    env.reset()
    assert env._state is not None
    env._state.projectiles.append(Projectile("test", "bot-1", 50, 50, 0, 0))
    _, reward, terminated, truncated, info = env.step(4)
    assert info["agent_score"] == -1
    assert info["task_outcome"] == "hit"
    assert reward == -1
    assert terminated and not truncated


def test_task_time_limit_truncates():
    env = ArenaEnv(scenario=corner_spawn(), task=EscapeCorner(max_ticks=2))
    env.reset()
    assert not env.step(0)[3]
    obs, _, terminated, truncated, info = env.step(0)
    assert obs[-5] == 1.0
    assert truncated and not terminated
    assert info["task_outcome"] == "timeout"


def test_invalid_layout_and_impossible_task_are_rejected():
    env = ArenaEnv(config=TrainingConfig(max_opponents=1))
    with pytest.raises(ValueError, match="requires 2 bots"):
        env.reset(options={"scenario": corner_spawn()})
    outside = ArenaScenario(name="bad", agent=Spawn(x=2001, y=0))
    with pytest.raises(ValueError, match="outside arena"):
        ArenaEnv(scenario=outside).reset()
    with pytest.raises(ValueError, match="inside the escape radius"):
        ArenaEnv(scenario=corner_spawn(), task=EscapeCorner(distance=50)).reset()
    with pytest.raises(ValueError, match="arena diagonal"):
        ArenaEnv(scenario=corner_spawn(), task=EscapeCorner(distance=3000)).reset()
