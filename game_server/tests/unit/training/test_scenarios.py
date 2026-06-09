import pytest

from app.room.bot_models import BotPlayerView, BotWorldView
from app.room.round_phase import RoundPhase
from training.action_mapping import N_MOVEMENT_DIRECTIONS
from training.arena_env import RL_AGENT_ID, ArenaEnv
from training.config import TrainingConfig
from training.curriculum import build_curriculum_stages
from training.scenarios import StaticShooterStrategy


def test_static_shooter_strategy_stays_still_and_fires():
    view = BotWorldView(
        me=BotPlayerView(player_id="bot-1", x=0.0, y=0.0, gun_angle=0.0),
        others=[],
        tick=1,
        phase=RoundPhase.ACTIVE,
    )

    output = StaticShooterStrategy().decide(view)

    assert output.move_x == 0.0
    assert output.move_y == 0.0
    assert output.fire


def test_dodge_static_shooter_disables_agent_fire():
    env = ArenaEnv(
        config=TrainingConfig(
            max_opponents=1,
            opponent_difficulties=("easy",),
            scenario="dodge_static_shooter",
            round_length_seconds=999.0,
        )
    )
    env.reset()

    env.step(N_MOVEMENT_DIRECTIONS)  # idle + fire action

    assert env._state is not None
    agent = env._state.players[RL_AGENT_ID]
    assert not agent.fire_pressed


def test_self_play_scenario_requires_opponent_model():
    with pytest.raises(ValueError):
        ArenaEnv(
            config=TrainingConfig(
                max_opponents=1,
                opponent_difficulties=("easy",),
                scenario="self_play",
            )
        )


def test_build_curriculum_stages_chains_checkpoints(tmp_path):
    stages = build_curriculum_stages(
        output_root=tmp_path,
        episodes_per_stage=3,
        max_opponents=1,
        reward_policy="score_boundary_potential",
        round_length_seconds=10.0,
    )

    assert [stage.scenario for stage in stages] == [
        "dodge_static_shooter",
        "dodge_moving_shooter",
        "combat_easy",
        "self_play",
    ]
    assert "--init-model" not in stages[0].argv
    assert "--init-model" in stages[1].argv
    assert "--opponent-model" in stages[3].argv
    assert str(stages[2].output_dir / "arenafighter-v0_best.pt") in stages[3].argv
