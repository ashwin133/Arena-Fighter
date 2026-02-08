from app.game_objects.player import Player


class ScoreSystem:
    """Apply scoring rules for hits."""

    def apply_hit(self, shooter: Player | None, target: Player | None) -> None:
        """Apply hit scoring to shooter and target."""
        if shooter is not None:
            shooter.score += 1
        if target is not None:
            target.score = max(0, target.score - 1)
