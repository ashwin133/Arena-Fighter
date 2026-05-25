"""Map discrete action ids to BotControlOutput (move vector + fire bool)."""

from app.room.bot_models import BotControlOutput

N_MOVEMENT_DIRECTIONS = 9
N_FIRE_STATES = 2
N_ACTIONS = N_MOVEMENT_DIRECTIONS * N_FIRE_STATES

_DIAGONAL = 0.7071067811865476

_MOVE_VECTORS: tuple[tuple[float, float], ...] = (
    (0.0, 0.0),  # 0 idle
    (0.0, -1.0),  # 1 N
    (_DIAGONAL, -_DIAGONAL),  # 2 NE
    (1.0, 0.0),  # 3 E
    (_DIAGONAL, _DIAGONAL),  # 4 SE
    (0.0, 1.0),  # 5 S
    (-_DIAGONAL, _DIAGONAL),  # 6 SW
    (-1.0, 0.0),  # 7 W
    (-_DIAGONAL, -_DIAGONAL),  # 8 NW
)


def action_to_control(action_id: int) -> BotControlOutput:
    """Decode an action id in [0, 17] into a BotControlOutput.

    Layout: move_idx = action_id % 9, fire = action_id // 9.
    """
    if not 0 <= action_id < N_ACTIONS:
        raise ValueError(f"action_id must be in [0, {N_ACTIONS}); got {action_id}")
    move_idx = action_id % N_MOVEMENT_DIRECTIONS
    fire = bool(action_id // N_MOVEMENT_DIRECTIONS)
    move_x, move_y = _MOVE_VECTORS[move_idx]
    return BotControlOutput(move_x=move_x, move_y=move_y, fire=fire)
