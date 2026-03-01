from app.game_objects.player import Player
from app.room.score_system import ScoreSystem


def test_apply_hit_awards_shooter_and_penalizes_target() -> None:
    system = ScoreSystem()
    shooter = Player("shooter", 0.0, 0.0)
    shooter.score = 10
    target = Player("target", 0.0, 0.0)
    target.score = 3

    system.apply_hit(target, shooter=shooter)

    assert shooter.score == 11
    assert target.score == 2


def test_apply_hit_allows_negative_scores() -> None:
    system = ScoreSystem()
    target = Player("target", 0.0, 0.0)
    target.score = 0

    system.apply_hit(target)

    assert target.score == -1


def test_apply_hit_does_not_award_self_hits() -> None:
    system = ScoreSystem()
    player = Player("player", 0.0, 0.0)
    player.score = 0

    system.apply_hit(player, shooter=player)

    assert player.score == -1
