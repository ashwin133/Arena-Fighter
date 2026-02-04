from dataclasses import dataclass


@dataclass(frozen=True)
class Arena:
    """Arena dimensions and helpers for boundary checks."""

    width: float
    height: float

    def clamp_position(self, x: float, y: float) -> tuple[float, float]:
        """Clamp a position to the arena bounds."""
        return (
            max(0.0, min(x, self.width)),
            max(0.0, min(y, self.height)),
        )

    def contains(self, x: float, y: float) -> bool:
        """Return True when the position is inside arena bounds."""
        return 0.0 <= x <= self.width and 0.0 <= y <= self.height
