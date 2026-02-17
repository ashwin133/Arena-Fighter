from enum import StrEnum


class RoundPhase(StrEnum):
    """Lifecycle phases for a lobby round."""

    WAITING = "waiting"
    ACTIVE = "active"
    ROUND_END = "round_end"
    COUNTDOWN = "countdown"
