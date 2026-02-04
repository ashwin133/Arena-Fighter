import asyncio
import math
import time

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState


class RoomTicker:
    """Drive the fixed-rate simulation tick for the room."""

    def __init__(
        self,
        state: RoomState,
        tick_hz: int,
        player_speed: float,
        arena_size: float,
        air_resistance: float,
        gun_rotation_speed_rad_per_sec: float,
        fire_cooldown_seconds: float,
        projectile_speed: float,
        projectile_radius: float,
        player_radius: float,
        round_length_seconds: float,
        spawn_strategy: SpawnStrategy,
    ) -> None:
        self._state = state
        self._tick_hz = tick_hz
        self._player_speed = player_speed
        self._arena_size = arena_size
        self._air_resistance = air_resistance
        self._gun_rotation_speed = gun_rotation_speed_rad_per_sec
        self._fire_cooldown_seconds = max(0.0, fire_cooldown_seconds)
        self._projectile_speed = projectile_speed
        self._projectile_radius = projectile_radius
        self._player_radius = player_radius
        self._round_length_seconds = max(0.0, round_length_seconds)
        self._spawn_strategy = spawn_strategy
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start the tick loop."""
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Stop the tick loop."""
        if self._task is None:
            return
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass

    async def _run(self) -> None:
        interval = 1.0 / float(self._tick_hz)
        try:
            while True:
                start = time.perf_counter()
                await self._tick(interval)
                await asyncio.sleep(max(0.0, interval - (time.perf_counter() - start)))
        except asyncio.CancelledError:
            pass

    async def _tick(self, dt: float) -> None:
        async with self._state.lock:
            self._advance_time(dt)
            self._update_players(dt)
            self._spawn_projectiles()
            self._step_projectiles(dt)
            self._state.tick += 1
            self._reset_round_if_needed()

    def _advance_time(self, dt: float) -> None:
        self._state.elapsed_seconds += dt
        self._state.round_elapsed_seconds += dt

    def _update_players(self, dt: float) -> None:
        for player in self._state.players.values():
            self._step_player(player, dt)
            self._rotate_gun(player, dt)

    def _step_player(self, player: Player, dt: float) -> None:
        player.step(
            dt,
            self._player_speed,
            self._arena_size,
            self._air_resistance,
        )

    def _rotate_gun(self, player: Player, dt: float) -> None:
        player.gun_angle = (player.gun_angle + self._gun_rotation_speed * dt) % math.tau

    def _spawn_projectiles(self) -> None:
        if not self._state.players:
            return
        now = self._state.elapsed_seconds
        for player in self._state.players.values():
            if not self._can_fire(player, now):
                continue
            self._state.projectiles.append(self._create_projectile(player))
            player.last_fire_time = now

    def _can_fire(self, player: Player, now: float) -> bool:
        return (now - player.last_fire_time) >= self._fire_cooldown_seconds

    def _create_projectile(self, player: Player) -> Projectile:
        projectile_id = f"projectile-{self._state.next_projectile_id}"
        self._state.next_projectile_id += 1
        vx, vy = self._projectile_velocity(player.gun_angle)
        return Projectile(
            projectile_id,
            owner_id=player.player_id,
            x=player.x,
            y=player.y,
            vx=vx,
            vy=vy,
        )

    def _projectile_velocity(self, angle: float) -> tuple[float, float]:
        return (
            math.cos(angle) * self._projectile_speed,
            math.sin(angle) * self._projectile_speed,
        )

    def _step_projectiles(self, dt: float) -> None:
        if not self._state.projectiles:
            return
        remaining: list[Projectile] = []
        for projectile in self._state.projectiles:
            if self._advance_projectile(projectile, dt):
                remaining.append(projectile)
        self._state.projectiles = remaining

    def _advance_projectile(self, projectile: Projectile, dt: float) -> bool:
        projectile.step(dt)
        if projectile.is_out_of_bounds(self._arena_size, self._arena_size):
            return False
        hit_player = self._find_hit_player(projectile)
        if hit_player is None:
            return True
        self._apply_hit(projectile.owner_id, hit_player.player_id)
        return False

    def _find_hit_player(self, projectile: Projectile) -> Player | None:
        if not self._state.players:
            return None
        hit_distance = self._player_radius + self._projectile_radius
        hit_distance_sq = hit_distance * hit_distance
        for player in self._state.players.values():
            if player.player_id == projectile.owner_id:
                continue
            dx = player.x - projectile.x
            dy = player.y - projectile.y
            if self._is_collision(dx, dy, hit_distance_sq):
                return player
        return None

    @staticmethod
    def _is_collision(dx: float, dy: float, hit_distance_sq: float) -> bool:
        return dx * dx + dy * dy <= hit_distance_sq

    def _apply_hit(self, shooter_id: str, target_id: str) -> None:
        shooter = self._state.players.get(shooter_id)
        if shooter is not None:
            shooter.score += 1
        target = self._state.players.get(target_id)
        if target is not None:
            target.score = max(0, target.score - 1)

    def _reset_round_if_needed(self) -> None:
        if self._round_length_seconds <= 0.0:
            return
        if self._state.round_elapsed_seconds < self._round_length_seconds:
            return
        self._state.round_elapsed_seconds = 0.0
        self._state.projectiles = []
        self._state.next_projectile_id = 1

        for index, player_id in enumerate(sorted(self._state.players.keys())):
            spawn_x, spawn_y = self._spawn_strategy.spawn(index)
            self._reset_player_for_round(
                self._state.players[player_id],
                spawn_x,
                spawn_y,
            )

    def _reset_player_for_round(self, player: Player, x: float, y: float) -> None:
        player.x = x
        player.y = y
        player.vel_x = 0.0
        player.vel_y = 0.0
        player.accel_x = 0.0
        player.accel_y = 0.0
        player.score = 0
        player.gun_angle = 0.0
        player.last_fire_time = self._state.elapsed_seconds
