import math
from dataclasses import dataclass
from typing import Literal

from app.game_objects.player import Player
from app.room.round_phase import RoundPhase
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState

BotDifficulty = Literal["easy", "medium", "hard"]
SUPPORTED_BOT_DIFFICULTIES = ("easy", "medium", "hard")
BOT_TARGET_EPSILON = 1e-6
_AIM_NOISE_FREQUENCY = 0.17
_STRAFE_SIGN_FREQUENCY = 0.11


@dataclass(frozen=True)
class BotProfile:
    """Behavior profile tuning values for a bot difficulty."""

    movement_scale: float
    preferred_distance: float
    distance_band: float
    strafe_scale: float
    aim_noise_radians: float
    max_fire_distance: float


BOT_PROFILES: dict[BotDifficulty, BotProfile] = {
    "easy": BotProfile(
        movement_scale=0.45,
        preferred_distance=520.0,
        distance_band=90.0,
        strafe_scale=0.12,
        aim_noise_radians=math.radians(12.0),
        max_fire_distance=700.0,
    ),
    "medium": BotProfile(
        movement_scale=0.7,
        preferred_distance=420.0,
        distance_band=70.0,
        strafe_scale=0.2,
        aim_noise_radians=math.radians(6.0),
        max_fire_distance=900.0,
    ),
    "hard": BotProfile(
        movement_scale=1.0,
        preferred_distance=320.0,
        distance_band=50.0,
        strafe_scale=0.32,
        aim_noise_radians=math.radians(2.0),
        max_fire_distance=1200.0,
    ),
}


class BotSystem:
    """Spawn bots and drive bot inputs for the active room round."""

    BOT_ID_PREFIX = "bot-"
    AIM_ALIGNMENT_TOLERANCE_RADIANS = math.radians(10.0)

    def __init__(
        self,
        spawn_strategy: SpawnStrategy,
        bot_count: int,
        bot_difficulty: BotDifficulty,
        gun_rotation_speed_rad_per_sec: float,
    ) -> None:
        self._spawn_strategy = spawn_strategy
        self._configured_bot_count = max(0, bot_count)
        self._profile = BOT_PROFILES[bot_difficulty]
        self._gun_rotation_speed_rad_per_sec = max(0.0, gun_rotation_speed_rad_per_sec)

    def sync_bots(self, state: RoomState) -> None:
        """Add/remove bots to match configured lobby capacity and human occupancy."""
        desired_bot_count = self._desired_bot_count(state)
        bot_ids = sorted(
            player_id
            for player_id, player in state.players.items()
            if player.is_bot
        )
        while len(bot_ids) > desired_bot_count:
            state.players.pop(bot_ids.pop(), None)

        while len(bot_ids) < desired_bot_count:
            bot_id = self._next_bot_id(state.players)
            spawn_x, spawn_y = self._spawn_strategy.spawn(len(state.players))
            state.players[bot_id] = Player(bot_id, spawn_x, spawn_y, is_bot=True)
            bot_ids.append(bot_id)

    def apply_bot_controls(self, state: RoomState, dt: float) -> None:
        """Update bot movement/aim/fire inputs for the current simulation phase."""
        if state.phase != RoundPhase.ACTIVE:
            self._reset_bot_inputs(state)
            return

        players = list(state.players.values())
        bots = [player for player in players if player.is_bot]
        if not bots:
            return

        for bot in bots:
            target = self._nearest_target(bot, players)
            if target is None:
                self._set_idle_action(bot)
                continue
            self._apply_single_bot(bot, target, tick=state.tick, dt=dt)

    def _desired_bot_count(self, state: RoomState) -> int:
        human_count = self._human_count(state)
        # Keep bot population at zero until a human is present in this lobby.
        if human_count == 0:
            return 0
        available_slots = max(0, state.max_players - human_count)
        return min(self._configured_bot_count, available_slots)

    @staticmethod
    def _human_count(state: RoomState) -> int:
        """Return the number of human players currently in the room."""
        return sum(1 for player in state.players.values() if not player.is_bot)

    @classmethod
    def _next_bot_id(cls, players: dict[str, Player]) -> str:
        index = 1
        while True:
            candidate = f"{cls.BOT_ID_PREFIX}{index}"
            if candidate not in players:
                return candidate
            index += 1

    @staticmethod
    def _nearest_target(bot: Player, players: list[Player]) -> Player | None:
        nearest: Player | None = None
        nearest_distance_sq = math.inf
        for candidate in players:
            if candidate.player_id == bot.player_id:
                continue
            dx = candidate.x - bot.x
            dy = candidate.y - bot.y
            distance_sq = dx * dx + dy * dy
            if distance_sq < nearest_distance_sq:
                nearest = candidate
                nearest_distance_sq = distance_sq
        return nearest

    def _apply_single_bot(self, bot: Player, target: Player, tick: int, dt: float) -> None:
        dx = target.x - bot.x
        dy = target.y - bot.y
        distance = math.hypot(dx, dy)
        if distance <= BOT_TARGET_EPSILON:
            self._set_idle_action(bot)
            return

        target_angle = math.atan2(dy, dx)
        desired_angle = self._apply_deterministic_aim_noise(
            target_angle,
            tick=tick,
            player_id=bot.player_id,
        )
        bot.gun_angle = self._rotate_towards(
            source_angle=bot.gun_angle,
            target_angle=desired_angle,
            max_radians=self._gun_rotation_speed_rad_per_sec * max(0.0, dt),
        )
        angle_error = abs(self._angle_delta(bot.gun_angle, target_angle))
        line_of_sight = self._has_line_of_sight(bot, target)
        bot.fire_pressed = (
            line_of_sight
            and angle_error <= self.AIM_ALIGNMENT_TOLERANCE_RADIANS
            and distance <= self._profile.max_fire_distance
        )
        bot.accel_x, bot.accel_y = self._movement_vector(
            dx=dx,
            dy=dy,
            distance=distance,
            tick=tick,
            player_id=bot.player_id,
        )

    @staticmethod
    def _set_idle_action(bot: Player) -> None:
        """Clear movement and fire input for a bot."""
        bot.accel_x = 0.0
        bot.accel_y = 0.0
        bot.fire_pressed = False

    @staticmethod
    def _has_line_of_sight(_bot: Player, _target: Player) -> bool:
        """Return whether the target is currently visible to the bot.

        Obstacles are not active in the current arena rules, so visibility is always true.
        """
        return True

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

        forward = 0.0
        lower_bound = self._profile.preferred_distance - self._profile.distance_band
        upper_bound = self._profile.preferred_distance + self._profile.distance_band
        if distance > upper_bound:
            forward = 1.0
        elif distance < lower_bound:
            forward = -1.0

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

    def _apply_deterministic_aim_noise(
        self,
        target_angle: float,
        *,
        tick: int,
        player_id: str,
    ) -> float:
        seed = self._seed(player_id)
        noise = self._deterministic_wave(tick=tick, seed=seed, frequency=_AIM_NOISE_FREQUENCY)
        return (target_angle + noise * self._profile.aim_noise_radians) % math.tau

    @staticmethod
    def _deterministic_strafe_sign(*, tick: int, player_id: str) -> float:
        seed = BotSystem._seed(player_id)
        return (
            1.0
            if BotSystem._deterministic_wave(
                tick=tick,
                seed=seed,
                frequency=_STRAFE_SIGN_FREQUENCY,
            )
            >= 0.0
            else -1.0
        )

    @staticmethod
    def _seed(player_id: str) -> int:
        return sum(ord(char) for char in player_id)

    @staticmethod
    def _deterministic_wave(*, tick: int, seed: int, frequency: float) -> float:
        """Return a deterministic sine wave in [-1, 1] for bot behavior modulation."""
        return math.sin((float(tick) + float(seed)) * frequency)

    @staticmethod
    def _angle_delta(source_angle: float, target_angle: float) -> float:
        return ((target_angle - source_angle + math.pi) % math.tau) - math.pi

    @staticmethod
    def _rotate_towards(
        source_angle: float,
        target_angle: float,
        max_radians: float,
    ) -> float:
        if max_radians <= 0.0:
            return source_angle % math.tau
        delta = BotSystem._angle_delta(source_angle, target_angle)
        clamped_delta = max(-max_radians, min(max_radians, delta))
        return (source_angle + clamped_delta) % math.tau

    @staticmethod
    def _reset_bot_inputs(state: RoomState) -> None:
        for player in state.players.values():
            if player.is_bot:
                BotSystem._set_idle_action(player)
