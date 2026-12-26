import math

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.arena import Arena
from app.room.clock import RoomClock
from app.room.config import CombatConfig
from app.room.projectile_ids import ProjectileIdGenerator
from app.room.score_system import ScoreSystem
from app.room.state import RoomState


class ProjectileSystem:
    """Handle projectile spawning, movement, and collisions."""

    def __init__(
        self,
        arena: Arena,
        combat_config: CombatConfig,
        clock: RoomClock,
        projectile_ids: ProjectileIdGenerator,
        score_system: ScoreSystem,
        spawn_freeze_ticks: int = 0,
    ) -> None:
        self._arena = arena
        self._combat = combat_config
        self._clock = clock
        self._projectile_ids = projectile_ids
        self._score_system = score_system
        self._spawn_freeze_ticks = max(0, spawn_freeze_ticks)

    def update(self, state: RoomState, dt: float) -> None:
        """Advance projectile simulation for the tick.

        Existing projectiles move first; newly spawned projectiles stay at the
        muzzle position until the next tick so clients can render the origin
        exactly at the gun tip.
        """
        state.projectiles = self._step_projectiles(state, dt)
        self._spawn_projectiles(state)

    def _spawn_projectiles(self, state: RoomState) -> None:
        if not state.players:
            return
        now = self._clock.elapsed_seconds
        for player in state.players.values():
            if not self._can_fire(player, now):
                continue
            state.projectiles.append(self._create_projectile(player))
            player.last_fire_time = now

    def _can_fire(self, player: Player, now: float) -> bool:
        if player.frozen or not player.fire_pressed:
            return False
        return (now - player.last_fire_time) >= self._combat.fire_cooldown_seconds

    def _create_projectile(self, player: Player) -> Projectile:
        projectile_id = self._projectile_ids.next_id()
        spawn_x, spawn_y = self._projectile_spawn_position(player)
        vx, vy = self._projectile_velocity(player.gun_angle)
        return Projectile(
            projectile_id,
            owner_id=player.player_id,
            x=spawn_x,
            y=spawn_y,
            vx=vx,
            vy=vy,
            lifetime_seconds=self._combat.projectile_lifetime_seconds,
            spawn_freeze_ticks=self._spawn_freeze_ticks,
        )

    def _projectile_spawn_position(self, player: Player) -> tuple[float, float]:
        muzzle_distance = self._combat.player_radius + self._combat.gun_barrel_length
        return (
            player.x + math.cos(player.gun_angle) * muzzle_distance,
            player.y + math.sin(player.gun_angle) * muzzle_distance,
        )

    def _projectile_velocity(self, angle: float) -> tuple[float, float]:
        return (
            math.cos(angle) * self._combat.projectile_speed,
            math.sin(angle) * self._combat.projectile_speed,
        )

    def _step_projectiles(self, state: RoomState, dt: float) -> list[Projectile]:
        if not state.projectiles:
            return []
        remaining: list[Projectile] = []
        for projectile in state.projectiles:
            if self._advance_projectile(state, projectile, dt):
                remaining.append(projectile)
        return remaining

    def _advance_projectile(
        self, state: RoomState, projectile: Projectile, dt: float
    ) -> bool:
        projectile.step(dt)
        if projectile.is_expired():
            return False
        projectile.bounce_within_bounds(
            self._arena.width,
            self._arena.height,
            self._combat.projectile_radius,
        )
        hit_player = self._find_hit_player(state, projectile)
        if hit_player is None:
            return True
        can_score = hit_player.take_hit(
            self._combat.hit_freeze_seconds, self._combat.hit_cooldown_seconds
        )
        if can_score:
            shooter = state.players.get(projectile.owner_id)
            self._score_system.apply_hit(hit_player, shooter=shooter)
        return False

    def _find_hit_player(
        self, state: RoomState, projectile: Projectile
    ) -> Player | None:
        if not state.players:
            return None
        hit_distance = self._combat.player_radius + self._combat.projectile_radius
        hit_distance_sq = hit_distance * hit_distance
        for player in state.players.values():
            dx = player.x - projectile.x
            dy = player.y - projectile.y
            if self._is_collision(dx, dy, hit_distance_sq):
                return player
        return None

    @staticmethod
    def _is_collision(dx: float, dy: float, hit_distance_sq: float) -> bool:
        return dx * dx + dy * dy <= hit_distance_sq
