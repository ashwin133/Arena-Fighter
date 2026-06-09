from app.game_objects.player import Bot, Player
from app.room.bot_models import (
    BotControlOutput,
    BotControlStrategy,
    BotPlayerView,
    BotProjectileView,
    BotWorldView,
)
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState


class BotSystem:
    """Spawn bots and compute bot control inputs for the active room round.

    Each bot carries its own ``BotControlStrategy``.  This system builds a
    ``BotWorldView`` for every bot and delegates decision-making to the
    strategy on the ``Bot`` object.  It never directly mutates ``Player``
    state — the caller is responsible for applying the returned outputs.
    """

    BOT_ID_PREFIX = "bot-"

    def __init__(
        self,
        spawn_strategy: SpawnStrategy,
        strategies: list[BotControlStrategy],
    ) -> None:
        self._spawn_strategy = spawn_strategy
        self._strategies = strategies

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def sync_bots(self, state: RoomState) -> None:
        """Add/remove bots to match configured lobby capacity and human occupancy."""
        desired = self._desired_bot_count(state)
        bot_ids = sorted(pid for pid, p in state.players.items() if p.is_bot)

        while len(bot_ids) > desired:
            state.players.pop(bot_ids.pop(), None)

        while len(bot_ids) < desired:
            # Guard: stop if we've exhausted the pre-configured strategy list,
            # which caps the maximum number of bots per lobby.
            if len(bot_ids) >= len(self._strategies):
                break
            strategy = self._strategies[len(bot_ids)]
            bot_id = self._next_bot_id(state.players)
            x, y = self._spawn_strategy.spawn(len(state.players))
            state.players[bot_id] = Bot(bot_id, x, y, strategy=strategy)
            bot_ids.append(bot_id)

    # ------------------------------------------------------------------
    # Control computation
    # ------------------------------------------------------------------

    def compute_bot_controls(self, state: RoomState) -> dict[str, BotControlOutput]:
        """Return a mapping of bot player_id to their computed control output.

        Builds a ``BotWorldView`` for each bot from *state* (read-only) and
        delegates to the bot's strategy.
        """
        all_views = self._build_player_views(state)
        projectile_views = self._build_projectile_views(state)
        results: dict[str, BotControlOutput] = {}

        for player in state.players.values():
            if not isinstance(player, Bot):
                continue
            me = BotPlayerView(
                player_id=player.player_id,
                x=player.x,
                y=player.y,
                vel_x=player.vel_x,
                vel_y=player.vel_y,
                gun_angle=player.gun_angle,
            )
            others = [v for v in all_views if v.player_id != player.player_id]
            view = BotWorldView(
                me=me,
                others=others,
                projectiles=projectile_views,
                tick=state.tick,
                phase=state.phase,
            )
            results[player.player_id] = player.strategy.decide(view)

        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _desired_bot_count(self, state: RoomState) -> int:
        human_count = sum(1 for p in state.players.values() if not p.is_bot)
        if human_count == 0:
            return 0
        available_slots = max(0, state.max_players - human_count)
        return min(len(self._strategies), available_slots)

    @classmethod
    def _next_bot_id(cls, players: dict[str, Player]) -> str:
        index = 1
        while True:
            candidate = f"{cls.BOT_ID_PREFIX}{index}"
            if candidate not in players:
                return candidate
            index += 1

    @staticmethod
    def _build_player_views(state: RoomState) -> list[BotPlayerView]:
        return [
            BotPlayerView(
                player_id=p.player_id,
                x=p.x,
                y=p.y,
                vel_x=p.vel_x,
                vel_y=p.vel_y,
                gun_angle=p.gun_angle,
            )
            for p in state.players.values()
        ]

    @staticmethod
    def _build_projectile_views(state: RoomState) -> list[BotProjectileView]:
        return [
            BotProjectileView(
                projectile_id=p.projectile_id,
                owner_id=p.owner_id,
                x=p.x,
                y=p.y,
                vx=p.vx,
                vy=p.vy,
            )
            for p in state.projectiles
        ]
