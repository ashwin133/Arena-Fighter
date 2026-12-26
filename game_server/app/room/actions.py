from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlayerAction:
    """One fighter's desired movement and trigger state, independent of input source."""

    move_x: float = 0.0
    move_y: float = 0.0
    fire: bool = False
