class RoomClock:
    """Track elapsed time for the room and the current round."""

    def __init__(self) -> None:
        self.elapsed_seconds: float = 0.0
        self.round_elapsed_seconds: float = 0.0

    def advance_elapsed(self, dt: float) -> None:
        """Advance the total room elapsed counter."""
        self.elapsed_seconds += dt

    def advance_round(self, dt: float) -> None:
        """Advance the active-round elapsed counter."""
        self.round_elapsed_seconds += dt

    def reset_round(self) -> None:
        """Reset the round timer."""
        self.round_elapsed_seconds = 0.0

    def reset_all(self) -> None:
        """Reset the room and round timers."""
        self.elapsed_seconds = 0.0
        self.round_elapsed_seconds = 0.0
