from dataclasses import dataclass


@dataclass(frozen=True)
class RoundStanding:
    """Ranked score entry captured when a round ends."""

    rank: int
    player_id: str
    score: int


def serialize_round_standings(
    standings: list[RoundStanding],
) -> list[dict[str, int | str]]:
    """Convert internal standings to protocol-friendly payload rows."""
    return [
        {"rank": standing.rank, "id": standing.player_id, "score": standing.score}
        for standing in standings
    ]
