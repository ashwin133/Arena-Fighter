class SpawnStrategy:
    """Determine spawn positions for new players."""

    def __init__(self, arena_size: float, spacing: float = 30.0) -> None:
        self._arena_size = arena_size
        self._spacing = spacing

    def spawn(self, player_count: int) -> tuple[float, float]:
        """Return a spawn position based on the current player count."""
        center = self._arena_size / 2
        offset = float(player_count * self._spacing)
        spawn_x = min(self._arena_size, center + offset)
        spawn_y = min(self._arena_size, center)
        return spawn_x, spawn_y
