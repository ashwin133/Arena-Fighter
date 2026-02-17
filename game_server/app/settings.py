import math
import os
from typing import cast

from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.room.bot_system import SUPPORTED_BOT_DIFFICULTIES, BotDifficulty
from app.room.config import CombatConfig, MovementConfig, RoundConfig

SETTINGS_ENV_FILE_VAR = "GAME_SERVER_ENV_FILE"
DEFAULT_SETTINGS_ENV_FILE = ".env"
DEFAULT_BOT_COUNTS = "lobby-1:1,lobby-2:2,lobby-3:3"
DEFAULT_BOT_DIFFICULTIES = "lobby-1:easy,lobby-2:medium,lobby-3:hard"


class ArenaSettings(BaseModel):
    """Arena dimensions used for simulation."""

    model_config = ConfigDict(frozen=True)

    width: float = 2000.0
    height: float = 2000.0


class GameServerSettings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        env_nested_delimiter="__",
    )

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_id_field: str = "sub"
    service_secret: str = "dev-service-secret"
    backend_base_url: str = "http://backend:8000"
    tick_hz: int = 60
    snapshot_hz: int = 20
    state_log_interval_seconds: float = 5.0
    arena: ArenaSettings = ArenaSettings()
    movement: MovementConfig = MovementConfig(
        player_speed=1000.0,
        air_resistance=0.4,
    )
    combat: CombatConfig = CombatConfig(
        gun_rotation_speed_rad_per_sec=math.pi / 5,
        fire_cooldown_seconds=0.5,
        projectile_speed=800.0,
        projectile_radius=4.0,
        projectile_lifetime_seconds=5.0,
        player_radius=30.0,
        gun_barrel_length=60.0,
    )
    round: RoundConfig = RoundConfig(
        round_length_seconds=60.0,
        round_end_ack_seconds=3.0,
        countdown_seconds=10.0,
    )
    lobby_bot_counts: str = DEFAULT_BOT_COUNTS
    lobby_bot_difficulties: str = DEFAULT_BOT_DIFFICULTIES
    client_handshake_timeout_seconds: float = 5.0
    default_run_id: str = "lobby-1"

    def resolve_lobby_bot_counts(self, lobby_ids: tuple[str, ...]) -> dict[str, int]:
        """Resolve configured bot counts for the provided lobby ids."""
        return parse_lobby_int_map(
            self.lobby_bot_counts,
            lobby_ids=lobby_ids,
            default_value=0,
            field_name="lobby_bot_counts",
        )

    def resolve_lobby_bot_difficulties(
        self, lobby_ids: tuple[str, ...]
    ) -> dict[str, BotDifficulty]:
        """Resolve configured bot difficulty for the provided lobby ids."""
        raw_values = parse_lobby_string_map(
            self.lobby_bot_difficulties,
            lobby_ids=lobby_ids,
            default_value="medium",
            field_name="lobby_bot_difficulties",
        )
        return {
            lobby_id: _validate_bot_difficulty(lobby_id, raw_value)
            for lobby_id, raw_value in raw_values.items()
        }


def parse_lobby_int_map(
    raw_value: str,
    *,
    lobby_ids: tuple[str, ...],
    default_value: int,
    field_name: str,
) -> dict[str, int]:
    """Parse `<lobby>:<int>` comma-separated values with strict key validation."""
    parsed = parse_lobby_string_map(
        raw_value,
        lobby_ids=lobby_ids,
        default_value=str(default_value),
        field_name=field_name,
    )
    result: dict[str, int] = {}
    for lobby_id, value in parsed.items():
        try:
            count = int(value)
        except ValueError as exc:
            raise ValueError(
                f"Invalid integer for {field_name} entry `{lobby_id}:{value}`."
            ) from exc
        if count < 0:
            raise ValueError(
                f"Negative values are not allowed for {field_name}: `{lobby_id}:{value}`."
            )
        result[lobby_id] = count
    return result


def parse_lobby_string_map(
    raw_value: str,
    *,
    lobby_ids: tuple[str, ...],
    default_value: str,
    field_name: str,
) -> dict[str, str]:
    """Parse `<lobby>:<value>` comma-separated values with strict key validation."""
    result: dict[str, str] = {lobby_id: default_value for lobby_id in lobby_ids}
    if not raw_value.strip():
        return result

    entries = [entry.strip() for entry in raw_value.split(",") if entry.strip()]
    for entry in entries:
        lobby_id, value = _split_lobby_entry(entry, field_name)
        if lobby_id not in result:
            raise ValueError(
                f"Unknown lobby id `{lobby_id}` in {field_name}. Expected one of {lobby_ids}."
            )
        if not value:
            raise ValueError(f"Missing value for {field_name} entry `{entry}`.")
        result[lobby_id] = value
    return result


def _split_lobby_entry(entry: str, field_name: str) -> tuple[str, str]:
    """Split one `<lobby>:<value>` mapping entry with validation."""
    if ":" not in entry:
        raise ValueError(
            f"Invalid {field_name} entry `{entry}`; expected `<lobby>:<value>`."
        )
    lobby_id, value = [part.strip() for part in entry.split(":", 1)]
    return lobby_id, value


def _validate_bot_difficulty(lobby_id: str, value: str) -> BotDifficulty:
    """Validate a configured bot difficulty string and return the typed literal."""
    if value not in SUPPORTED_BOT_DIFFICULTIES:
        raise ValueError(
            f"Unsupported bot difficulty `{value}` for `{lobby_id}`. "
            f"Expected one of {SUPPORTED_BOT_DIFFICULTIES}."
        )
    return cast(BotDifficulty, value)


def load_settings() -> GameServerSettings:
    """Load settings using an overridable env file path."""
    env_file = os.getenv(SETTINGS_ENV_FILE_VAR, DEFAULT_SETTINGS_ENV_FILE)
    return GameServerSettings(_env_file=env_file)
