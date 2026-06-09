from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field

from app.room.round_phase import RoundPhase

BotDifficulty = Literal["easy", "medium", "hard"]
SUPPORTED_BOT_DIFFICULTIES = ("easy", "medium", "hard")


class BotProfile(BaseModel, frozen=True):
    """Behavior-tuning values for a bot difficulty level."""

    movement_scale: float
    preferred_distance: float
    distance_band: float
    strafe_scale: float
    max_fire_distance: float


class BotPlayerView(BaseModel, frozen=True):
    """Read-only snapshot of a single player, as seen by a bot."""

    player_id: str
    x: float
    y: float
    vel_x: float = 0.0
    vel_y: float = 0.0
    gun_angle: float


class BotProjectileView(BaseModel, frozen=True):
    """Read-only snapshot of a single projectile, as seen by a bot."""

    projectile_id: str
    owner_id: str
    x: float
    y: float
    vx: float
    vy: float


class BotWorldView(BaseModel, frozen=True):
    """Read-only world state provided to bot decision-making.

    Mirrors the information a human client receives via SnapshotMessage.
    """

    me: BotPlayerView
    others: list[BotPlayerView]
    projectiles: list[BotProjectileView] = Field(default_factory=list)
    tick: int
    phase: RoundPhase


class BotControlOutput(BaseModel, frozen=True):
    """Control intent produced by a bot, equivalent to InputMessage fields."""

    move_x: float
    move_y: float
    fire: bool


class BotControlStrategy(ABC):
    """Abstract base class for bot decision-making strategies."""

    @abstractmethod
    def decide(self, view: BotWorldView) -> BotControlOutput: ...


BOT_PROFILES: dict[BotDifficulty, BotProfile] = {
    "easy": BotProfile(
        movement_scale=0.45,
        preferred_distance=520.0,
        distance_band=90.0,
        strafe_scale=0.12,
        max_fire_distance=700.0,
    ),
    "medium": BotProfile(
        movement_scale=0.7,
        preferred_distance=420.0,
        distance_band=70.0,
        strafe_scale=0.2,
        max_fire_distance=900.0,
    ),
    "hard": BotProfile(
        movement_scale=1.0,
        preferred_distance=320.0,
        distance_band=50.0,
        strafe_scale=0.32,
        max_fire_distance=1200.0,
    ),
}
