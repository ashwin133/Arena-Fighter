import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.settings import (
    GameServerSettings,
    load_settings,
    parse_lobby_int_map,
    parse_lobby_string_map,
)


def test_settings_include_gun_and_round_defaults() -> None:
    settings = GameServerSettings()

    assert settings.arena.width == 2000.0
    assert settings.arena.height == 2000.0
    assert settings.movement.player_speed == 1000.0
    assert settings.movement.air_resistance == 0.4
    assert settings.combat.gun_rotation_speed_rad_per_sec == math.pi / 5
    assert settings.combat.fire_cooldown_seconds == 0.5
    assert settings.combat.projectile_speed == 800.0
    assert settings.combat.projectile_radius == 4.0
    assert settings.combat.projectile_lifetime_seconds == 5.0
    assert settings.combat.player_radius == 30.0
    assert settings.combat.gun_barrel_length == 60.0
    assert settings.round.round_length_seconds == 60.0
    assert settings.round.round_end_ack_seconds == 3.0
    assert settings.round.countdown_seconds == 10.0
    assert settings.default_run_id == "lobby-1"
    assert settings.lobby_bot_counts == "lobby-1:1,lobby-2:2,lobby-3:3"
    assert settings.lobby_bot_difficulties == "lobby-1:easy,lobby-2:medium,lobby-3:hard"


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


def test_parse_lobby_int_map_parses_counts() -> None:
    parsed = parse_lobby_int_map(
        "lobby-1:2,lobby-3:5",
        lobby_ids=("lobby-1", "lobby-2", "lobby-3"),
        default_value=0,
        field_name="lobby_bot_counts",
    )
    assert parsed == {"lobby-1": 2, "lobby-2": 0, "lobby-3": 5}


def test_parse_lobby_string_map_rejects_unknown_lobby() -> None:
    with pytest.raises(ValueError):
        parse_lobby_string_map(
            "lobby-4:hard",
            lobby_ids=("lobby-1", "lobby-2", "lobby-3"),
            default_value="medium",
            field_name="lobby_bot_difficulties",
        )


def test_resolve_lobby_bot_difficulties_rejects_unsupported_value() -> None:
    settings = GameServerSettings(lobby_bot_difficulties="lobby-2:impossible")
    with pytest.raises(ValueError):
        settings.resolve_lobby_bot_difficulties(("lobby-1", "lobby-2", "lobby-3"))


def test_resolve_lobby_bot_counts_uses_defaults_for_unspecified_lobbies() -> None:
    settings = GameServerSettings(lobby_bot_counts="lobby-2:4")
    counts = settings.resolve_lobby_bot_counts(("lobby-1", "lobby-2", "lobby-3"))
    assert counts == {"lobby-1": 0, "lobby-2": 4, "lobby-3": 0}
