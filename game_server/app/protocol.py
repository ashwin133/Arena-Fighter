from typing import Literal

from pydantic import BaseModel, Field


class Vector2(BaseModel):
    """Simple 2D vector used for inputs and positions."""

    x: float = 0.0
    y: float = 0.0


class ClientHandshakeMessage(BaseModel):
    """Handshake message used to join a room."""

    type: Literal["hello"]
    run_id: str
    token: str


class InputMessage(BaseModel):
    """Player input message containing movement intent."""

    type: Literal["input"]
    seq: int = Field(ge=0)
    move: Vector2
    fire: bool = False


class CombatConfigPayload(BaseModel):
    """Combat sizing values sent to clients for consistent rendering."""

    player_radius: float
    gun_barrel_length: float
    projectile_radius: float


class WelcomeMessage(BaseModel):
    """Server welcome message sent after successful handshake."""

    type: Literal["welcome"] = "welcome"
    your_id: str
    tick_hz: int
    snapshot_hz: int
    combat: CombatConfigPayload


class PlayerSnapshot(BaseModel):
    """Snapshot payload for a single player."""

    id: str
    x: float
    y: float
    is_you: bool = False
    gun_angle: float = 0.0
    score: int = 0


class ProjectileSnapshot(BaseModel):
    """Snapshot payload for a single projectile."""

    id: str
    owner_id: str
    x: float
    y: float


class SnapshotMessage(BaseModel):
    """Snapshot broadcast for all players in the room."""

    type: Literal["snapshot"] = "snapshot"
    tick: int
    round: int
    elapsed_seconds: float
    round_elapsed_seconds: float
    you: PlayerSnapshot | None
    players: list[PlayerSnapshot]
    projectiles: list[ProjectileSnapshot] = Field(default_factory=list)
    combat: CombatConfigPayload
