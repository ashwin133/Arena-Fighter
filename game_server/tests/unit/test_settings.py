import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.settings import (
    GameServerSettings,
    load_settings,
)
from training.config import TrainingConfig


def test_settings_include_gun_and_round_defaults() -> None:
    settings = GameServerSettings()

    assert settings.arena.width == 2000.0
    assert settings.arena.height == 2000.0
    assert settings.movement.player_speed == 1000.0
    assert settings.movement.air_resistance == 0.4
    assert settings.combat.gun_rotation_speed_rad_per_sec == math.pi / 5
    assert settings.combat.fire_cooldown_seconds == 1.0
    assert settings.combat.projectile_speed == 800.0
    assert settings.combat.projectile_radius == 20.0
    assert settings.combat.projectile_spawn_freeze_ticks == 3
    assert settings.combat.projectile_lifetime_seconds == 5.0
    assert settings.combat.player_radius == 30.0
    assert settings.combat.gun_barrel_length == 60.0
    assert settings.round.round_length_seconds == 60.0
    assert settings.round.round_end_ack_seconds == 3.0
    assert settings.round.countdown_seconds == 10.0
    assert settings.default_run_id == "lobby-1"


def test_load_settings_reads_configured_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / "custom.env"
    env_file.write_text(
        "MOVEMENT__PLAYER_SPEED=2222.0\n"
        "MOVEMENT__AIR_RESISTANCE=0.2\n"
        "COMBAT__GUN_ROTATION_SPEED_RAD_PER_SEC=1.57\n"
        "COMBAT__FIRE_COOLDOWN_SECONDS=0.25\n"
        "COMBAT__PROJECTILE_SPEED=900.0\n"
        "COMBAT__PROJECTILE_RADIUS=3.0\n"
        "COMBAT__PROJECTILE_LIFETIME_SECONDS=6.0\n"
        "COMBAT__PLAYER_RADIUS=44.0\n"
        "COMBAT__GUN_BARREL_LENGTH=70.0\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GAME_SERVER_ENV_FILE", str(env_file))

    settings = load_settings()

    assert settings.movement.player_speed == 2222.0
    assert settings.movement.air_resistance == 0.2
    assert settings.combat.projectile_lifetime_seconds == 6.0
    assert settings.combat.player_radius == 44.0
    assert settings.combat.gun_barrel_length == 70.0


def test_load_settings_rejects_partial_nested_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / "partial.env"
    env_file.write_text(
        "MOVEMENT__PLAYER_SPEED=2222.0\nCOMBAT__PLAYER_RADIUS=44.0\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GAME_SERVER_ENV_FILE", str(env_file))

    with pytest.raises(ValidationError):
        load_settings()


def test_docker_and_training_share_simulation_defaults() -> None:
    settings = GameServerSettings(
        _env_file=Path(__file__).parents[2] / "game_server.env"
    )
    training = TrainingConfig().simulation
    assert settings.tick_hz == training.tick_hz
    assert settings.arena == training.arena
    assert settings.movement == training.movement
    assert settings.combat == training.combat
    assert settings.round == training.round
