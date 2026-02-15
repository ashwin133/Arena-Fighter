from app.game_objects.player import Player
from app.room.score_system import ScoreSystem


def test_apply_hit_penalizes_target_only() -> None:
    system = ScoreSystem()
    shooter = Player("shooter", 0.0, 0.0)
    shooter.score = 10
    target = Player("target", 0.0, 0.0)
    target.score = 3

    system.apply_hit(target)

    assert shooter.score == 10
    assert target.score == 2


def test_apply_hit_allows_negative_scores() -> None:
    system = ScoreSystem()
    target = Player("target", 0.0, 0.0)
    target.score = 0

    system.apply_hit(target)

    assert target.score == -1
