from app.room.arena import Arena


class SpawnStrategy:
    """Determine spawn positions for new players."""

    def __init__(self, arena: Arena, spacing: float = 30.0) -> None:
        self._arena = arena
        self._spacing = spacing

    def spawn(self, player_count: int) -> tuple[float, float]:
        """Return a spawn position based on the current player count."""
        center_x = self._arena.width / 2
        center_y = self._arena.height / 2
        offset = float(player_count * self._spacing)
        spawn_x = min(self._arena.width, center_x + offset)
        spawn_y = min(self._arena.height, center_y)
        return spawn_x, spawn_y
