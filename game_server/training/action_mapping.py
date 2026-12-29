"""Training and live bots share the same action order."""

from app.room.action_mapping import (
    N_ACTIONS,
    N_FIRE_STATES,
    N_MOVEMENT_DIRECTIONS,
    action_to_control,
)

__all__ = ["N_ACTIONS", "N_FIRE_STATES", "N_MOVEMENT_DIRECTIONS", "action_to_control"]
