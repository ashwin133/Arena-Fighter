from app.room.bot_models import BOT_PROFILES, BotControlStrategy
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.duel import DuelStrategy

_LOBBY_BOT_STRATEGIES: dict[str, list[BotControlStrategy]] = {
    "lobby-1": [
        HeuristicBotStrategy(BOT_PROFILES["easy"]),
    ],
    "lobby-2": [
        HeuristicBotStrategy(BOT_PROFILES["easy"]),
        HeuristicBotStrategy(BOT_PROFILES["medium"]),
    ],
    "lobby-3": [
        HeuristicBotStrategy(BOT_PROFILES["easy"]),
        HeuristicBotStrategy(BOT_PROFILES["medium"]),
        HeuristicBotStrategy(BOT_PROFILES["hard"]),
    ],
}


def create_lobby_bot_strategies(lobby_id: str) -> list[BotControlStrategy]:
    """Return the list of bot strategies configured for a lobby."""
    if lobby_id == "agent-duel":
        return [DuelStrategy()]
    return list(_LOBBY_BOT_STRATEGIES.get(lobby_id, []))
