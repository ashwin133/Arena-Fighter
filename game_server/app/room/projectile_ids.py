class ProjectileIdGenerator:
    """Generate sequential projectile ids."""

    def __init__(self, prefix: str = "projectile") -> None:
        self._prefix = prefix
        self._next_id = 1

    def next_id(self) -> str:
        """Return the next projectile id."""
        projectile_id = f"{self._prefix}-{self._next_id}"
        self._next_id += 1
        return projectile_id

    def reset(self) -> None:
        """Reset the id sequence."""
        self._next_id = 1
