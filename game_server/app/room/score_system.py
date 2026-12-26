from app.game_objects.player import Player


class ScoreSystem:
    """Apply scoring rules for hits."""

    def apply_hit(self, target: Player | None, shooter: Player | None = None) -> None:
        """Apply hit scoring: shooter +1 (except self-hit), target -1."""
        if target is None:
            return
        if shooter is not None and shooter is not target:
            shooter.score += 1
            shooter.scoring_hits += 1
        target.score -= 1
