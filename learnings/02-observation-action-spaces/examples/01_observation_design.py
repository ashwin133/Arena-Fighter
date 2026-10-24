"""
Observation Design — Building a feature vector from game state.

This demonstrates how our ObservationBuilder works, using a simplified
arena scenario. Shows normalization, relative coordinates, zero-padding,
and one-hot encoding.

Run: python 01_observation_design.py
"""

import numpy as np
import math


# ---------------------------------------------------------------------------
# Simulated game types (simplified versions of our actual types)
# ---------------------------------------------------------------------------

class BotPlayerView:
    """What we know about one opponent."""
    def __init__(self, x: float, y: float, gun_angle: float):
        self.x = x
        self.y = y
        self.gun_angle = gun_angle


class ProjectileView:
    """What we know about one projectile in flight."""
    def __init__(self, x: float, y: float, vx: float, vy: float):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy


class BotWorldView:
    """Everything the agent can see — built by the game server."""
    def __init__(
        self,
        own_x: float,
        own_y: float,
        own_gun_angle: float,
        opponents: list[BotPlayerView],
        projectiles: list[ProjectileView],
        tick: int,
        phase: str,
    ):
        self.own_x = own_x
        self.own_y = own_y
        self.own_gun_angle = own_gun_angle
        self.opponents = opponents
        self.projectiles = projectiles
        self.tick = tick
        self.phase = phase


# ---------------------------------------------------------------------------
# ObservationBuilder — the key class
# ---------------------------------------------------------------------------

class ObservationBuilder:
    """
    Converts BotWorldView → fixed-size numpy array.

    This is the bridge between the game's data types and the neural network's
    input format. Every design choice here affects what the agent can learn.
    """

    PHASES = ["waiting", "active", "round_end", "countdown"]

    def __init__(
        self,
        max_opponents: int,
        max_projectiles: int,
        arena_width: float,
        arena_height: float,
        max_ticks: int = 3600,
        max_projectile_speed: float = 800.0,
    ):
        self.max_opponents = max_opponents
        self.max_projectiles = max_projectiles
        self.arena_width = arena_width
        self.arena_height = arena_height
        self.arena_diagonal = math.sqrt(arena_width**2 + arena_height**2)
        self.max_ticks = max_ticks
        self.max_projectile_speed = max_projectile_speed

        # Calculate observation dimension
        self.own_features = 3                          # x, y, gun_angle
        self.per_opponent = 5                          # dx, dy, dist, angle, gun_angle
        self.per_projectile = 5                        # rel_dx, rel_dy, vel_dx, vel_dy, present
        self.global_features = 1 + len(self.PHASES)    # tick + phase one-hot
        self.obs_dim = (
            self.own_features
            + self.max_opponents * self.per_opponent
            + self.max_projectiles * self.per_projectile
            + self.global_features
        )

    def build(self, view: BotWorldView) -> np.ndarray:
        """
        Convert a BotWorldView to a normalized feature vector.

        Returns: numpy array of shape (obs_dim,)
        """
        obs = np.zeros(self.obs_dim, dtype=np.float32)
        idx = 0

        # --- Own state (3 features) ---
        obs[idx] = view.own_x / self.arena_width       # Normalize to [0, 1]
        obs[idx + 1] = view.own_y / self.arena_height
        obs[idx + 2] = view.own_gun_angle / (2 * math.pi)
        idx += self.own_features

        # --- Per-opponent features (5 × max_opponents, zero-padded) ---
        for i, opp in enumerate(view.opponents[: self.max_opponents]):
            # Relative position (not absolute!)
            dx = opp.x - view.own_x
            dy = opp.y - view.own_y
            distance = math.sqrt(dx**2 + dy**2)
            angle_to_target = math.atan2(dy, dx)  # [-π, π]

            obs[idx + i * 5 + 0] = dx / self.arena_diagonal         # [-1, 1]
            obs[idx + i * 5 + 1] = dy / self.arena_diagonal         # [-1, 1]
            obs[idx + i * 5 + 2] = distance / self.arena_diagonal   # [0, 1]
            obs[idx + i * 5 + 3] = (angle_to_target + math.pi) / (2 * math.pi)  # [0, 1]
            obs[idx + i * 5 + 4] = opp.gun_angle / (2 * math.pi)   # [0, 1]

        # Remaining opponent slots stay zero (zero-padding)
        idx += self.max_opponents * self.per_opponent

        # --- Per-projectile features (5 × max_projectiles, zero-padded) ---
        # Sort projectiles by distance to agent (nearest first)
        proj_with_dist = []
        for proj in view.projectiles:
            dx = proj.x - view.own_x
            dy = proj.y - view.own_y
            dist = math.sqrt(dx**2 + dy**2)
            proj_with_dist.append((dist, proj))
        proj_with_dist.sort(key=lambda p: p[0])

        for j, (_, proj) in enumerate(proj_with_dist[: self.max_projectiles]):
            dx = proj.x - view.own_x
            dy = proj.y - view.own_y

            obs[idx + j * 5 + 0] = dx / self.arena_diagonal                    # [-1, 1]
            obs[idx + j * 5 + 1] = dy / self.arena_diagonal                    # [-1, 1]
            obs[idx + j * 5 + 2] = proj.vx / self.max_projectile_speed         # [-1, 1]
            obs[idx + j * 5 + 3] = proj.vy / self.max_projectile_speed         # [-1, 1]
            obs[idx + j * 5 + 4] = 1.0                                         # present flag

        # Remaining projectile slots stay zero (zero-padded, present=0.0)
        idx += self.max_projectiles * self.per_projectile

        # --- Global features ---
        obs[idx] = view.tick / self.max_ticks  # Normalized tick [0, 1]
        idx += 1

        # Phase one-hot encoding
        for j, phase_name in enumerate(self.PHASES):
            obs[idx + j] = 1.0 if view.phase == phase_name else 0.0
        idx += len(self.PHASES)

        assert idx == self.obs_dim, f"Expected {self.obs_dim}, filled {idx}"
        return obs


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def main():
    # Create builder for a 6-player lobby (5 max opponents, 10 max projectiles)
    builder = ObservationBuilder(
        max_opponents=5,
        max_projectiles=10,
        arena_width=2000.0,
        arena_height=2000.0,
        max_ticks=3600,
    )
    print(f"Observation dimension: {builder.obs_dim}")
    print(f"  Own state:    {builder.own_features} features")
    print(f"  Opponents:    {builder.max_opponents} × {builder.per_opponent} = {builder.max_opponents * builder.per_opponent} features")
    print(f"  Projectiles:  {builder.max_projectiles} × {builder.per_projectile} = {builder.max_projectiles * builder.per_projectile} features")
    print(f"  Global:       {builder.global_features} features")
    print()

    # --- Scenario 1: 3 opponents alive, 2 projectiles in flight ---
    view = BotWorldView(
        own_x=500.0,
        own_y=500.0,
        own_gun_angle=1.57,  # ~π/2 = facing up
        opponents=[
            BotPlayerView(x=800.0, y=600.0, gun_angle=3.14),
            BotPlayerView(x=300.0, y=200.0, gun_angle=0.0),
            BotPlayerView(x=1500.0, y=1500.0, gun_angle=4.71),
        ],
        projectiles=[
            ProjectileView(x=600.0, y=520.0, vx=-400.0, vy=100.0),   # incoming from right
            ProjectileView(x=480.0, y=300.0, vx=0.0, vy=500.0),      # incoming from above
        ],
        tick=1800,  # Halfway through
        phase="active",
    )

    obs = builder.build(view)
    print("Scenario 1: 3 opponents alive, 2 projectiles in flight, mid-round")
    print(f"  Observation: {obs}")
    print(f"  Shape: {obs.shape}")
    print(f"  Range: [{obs.min():.3f}, {obs.max():.3f}]")
    print()

    # Label each feature
    labels = ["own_x", "own_y", "own_gun_angle"]
    for i in range(builder.max_opponents):
        prefix = f"opp{i}"
        labels.extend([
            f"{prefix}_dx", f"{prefix}_dy", f"{prefix}_dist",
            f"{prefix}_angle", f"{prefix}_gun"
        ])
    for j in range(builder.max_projectiles):
        prefix = f"proj{j}"
        labels.extend([
            f"{prefix}_dx", f"{prefix}_dy", f"{prefix}_vx",
            f"{prefix}_vy", f"{prefix}_present"
        ])
    labels.append("tick_norm")
    labels.extend([f"phase_{p}" for p in ObservationBuilder.PHASES])

    print("Feature breakdown:")
    for i, (label, val) in enumerate(zip(labels, obs)):
        marker = ""
        if val == 0.0 and "opp" in label and int(label[3]) >= 3:
            marker = " ← zero-padded (no opponent)"
        if val == 0.0 and "proj" in label and "present" in label:
            marker = " ← zero-padded (no projectile)"
        if val == 1.0 and "proj" in label and "present" in label:
            marker = " ← projectile present"
        print(f"  [{i:2d}] {label:20s} = {val:+.4f}{marker}")

    # --- Scenario 2: Same positions but different phase ---
    print("\n\nScenario 2: Same positions, but phase = 'countdown'")
    view.phase = "countdown"
    obs2 = builder.build(view)
    phase_idx = builder.obs_dim - len(ObservationBuilder.PHASES)
    print(f"  Phase features: {obs2[phase_idx:]}")
    print(f"  (Only 'countdown' bit is 1, rest are 0)")

    # --- Key insight: same observation → same action ---
    print("\n\nKey insight:")
    print("The neural network receives ONLY this array of numbers.")
    print("It has no concept of 'arena', 'player', or 'angle'.")
    print("Good observation design encodes everything the agent needs")
    print("to make good decisions, in a format the network can learn from.")


if __name__ == "__main__":
    main()
