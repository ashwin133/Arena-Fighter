from app.game_objects.player import Player


class ScoreSystem:
    """Apply scoring rules for hits."""

    def apply_hit(self, target: Player | None) -> None:
        """Apply hit scoring to a target player."""
        if target is None:
            return
        target.score -= 1
