import math

from app.game_objects.player import Player
from app.room.bot_models import (
    BOT_PROFILES,
    BotControlOutput,
    BotDifficulty,
    BotPlayerView,
    BotWorldView,
)
from app.room.round_phase import RoundPhase
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState

_BOT_TARGET_EPSILON = 1e-6
_STRAFE_SIGN_FREQUENCY = 0.11
_IDLE_OUTPUT = BotControlOutput(move_x=0.0, move_y=0.0, fire=False)


class BotSystem:
    """Spawn bots and compute bot control inputs for the active room round.

    This system is a pure decision engine: it reads a snapshot-like view of
    the world (``BotWorldView``) and returns control intents
    (``BotControlOutput``).  It never directly mutates ``Player`` state —
    the caller is responsible for applying the returned outputs.
    """

    BOT_ID_PREFIX = "bot-"
    AIM_ALIGNMENT_TOLERANCE_RADIANS = math.radians(10.0)

    def __init__(
        self,
        spawn_strategy: SpawnStrategy,
        bot_count: int,
        bot_difficulty: BotDifficulty,
    ) -> None:
        self._spawn_strategy = spawn_strategy
        self._configured_bot_count = max(0, bot_count)
        self._profile = BOT_PROFILES[bot_difficulty]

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
            bot_id = self._next_bot_id(state.players)
            x, y = self._spawn_strategy.spawn(len(state.players))
            state.players[bot_id] = Player(bot_id, x, y, is_bot=True)
            bot_ids.append(bot_id)

    # ------------------------------------------------------------------
    # Control computation
    # ------------------------------------------------------------------

    def compute_bot_controls(self, state: RoomState) -> dict[str, BotControlOutput]:
        """Return a mapping of bot player_id to their computed control output.

        Builds a ``BotWorldView`` for each bot from *state* (read-only) and
        runs the AI decision logic.
        """
        all_views = self._build_player_views(state)
        results: dict[str, BotControlOutput] = {}

        for player in state.players.values():
            if not player.is_bot:
                continue
            me = BotPlayerView(
                player_id=player.player_id,
                x=player.x,
                y=player.y,
                gun_angle=player.gun_angle,
            )
            others = [v for v in all_views if v.player_id != player.player_id]
            view = BotWorldView(
                me=me, others=others, tick=state.tick, phase=state.phase
            )
            results[player.player_id] = self._decide(view)

        return results

    # ------------------------------------------------------------------
    # Private — decision logic
    # ------------------------------------------------------------------

    def _decide(self, view: BotWorldView) -> BotControlOutput:
        if view.phase != RoundPhase.ACTIVE:
            return _IDLE_OUTPUT

        target = self._nearest_target(view.me, view.others)
        if target is None:
            return _IDLE_OUTPUT

        return self._compute_controls_for(view.me, target, view.tick)

    def _compute_controls_for(
        self, me: BotPlayerView, target: BotPlayerView, tick: int
    ) -> BotControlOutput:
        dx = target.x - me.x
        dy = target.y - me.y
        distance = math.hypot(dx, dy)

        if distance <= _BOT_TARGET_EPSILON:
            return _IDLE_OUTPUT

        angle_to_target = math.atan2(dy, dx)
        angle_error = abs(self._angle_delta(me.gun_angle, angle_to_target))

        fire = (
            angle_error <= self.AIM_ALIGNMENT_TOLERANCE_RADIANS
            and distance <= self._profile.max_fire_distance
        )
        move_x, move_y = self._movement_vector(
            dx=dx, dy=dy, distance=distance, tick=tick, player_id=me.player_id
        )
        return BotControlOutput(move_x=move_x, move_y=move_y, fire=fire)

    # ------------------------------------------------------------------
    # Private — targeting
    # ------------------------------------------------------------------

    @staticmethod
    def _nearest_target(
        me: BotPlayerView, others: list[BotPlayerView]
    ) -> BotPlayerView | None:
        nearest: BotPlayerView | None = None
        best_dist_sq = math.inf

        for candidate in others:
            dx = candidate.x - me.x
            dy = candidate.y - me.y
            dist_sq = dx * dx + dy * dy
            if dist_sq < best_dist_sq:
                nearest = candidate
                best_dist_sq = dist_sq

        return nearest

    # ------------------------------------------------------------------
    # Private — movement
    # ------------------------------------------------------------------

    def _movement_vector(
        self,
        *,
        dx: float,
        dy: float,
        distance: float,
        tick: int,
        player_id: str,
    ) -> tuple[float, float]:
        unit_x = dx / distance
        unit_y = dy / distance
        strafe_x = -unit_y
        strafe_y = unit_x

        lower = self._profile.preferred_distance - self._profile.distance_band
        upper = self._profile.preferred_distance + self._profile.distance_band

        if distance > upper:
            forward = 1.0
        elif distance < lower:
            forward = -1.0
        else:
            forward = 0.0

        strafe_sign = self._deterministic_strafe_sign(tick=tick, player_id=player_id)
        move_x = forward * unit_x + strafe_sign * self._profile.strafe_scale * strafe_x
        move_y = forward * unit_y + strafe_sign * self._profile.strafe_scale * strafe_y

        length = math.hypot(move_x, move_y)
        if length > 1.0:
            move_x /= length
            move_y /= length

        return (
            move_x * self._profile.movement_scale,
            move_y * self._profile.movement_scale,
        )

    # ------------------------------------------------------------------
    # Private — helpers
    # ------------------------------------------------------------------

    def _desired_bot_count(self, state: RoomState) -> int:
        human_count = sum(1 for p in state.players.values() if not p.is_bot)
        if human_count == 0:
            return 0
        available_slots = max(0, state.max_players - human_count)
        return min(self._configured_bot_count, available_slots)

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
            BotPlayerView(player_id=p.player_id, x=p.x, y=p.y, gun_angle=p.gun_angle)
            for p in state.players.values()
        ]

    @staticmethod
    def _deterministic_strafe_sign(*, tick: int, player_id: str) -> float:
        seed = sum(ord(c) * (i + 1) for i, c in enumerate(player_id))
        wave = math.sin((float(tick) + float(seed)) * _STRAFE_SIGN_FREQUENCY)
        return 1.0 if wave >= 0.0 else -1.0

    @staticmethod
    def _angle_delta(source: float, target: float) -> float:
        return ((target - source + math.pi) % math.tau) - math.pi
