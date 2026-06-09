"""Reward computation for ArenaEnv."""

HIT_REWARD = 1.0
HIT_PENALTY_SCALE = 2.0


def compute_step_reward(prev_score: int, curr_score: int) -> float:
    """Reward derived from the per-tick change in the agent's score."""
    delta = curr_score - prev_score
    if delta >= 0:
        return HIT_REWARD * float(delta)
    return -HIT_PENALTY_SCALE * float(-delta)


def compute_boundary_penalty(
    *,
    x: float,
    y: float,
    arena_width: float,
    arena_height: float,
    boundary_zone_fraction: float,
    boundary_penalty_scale: float,
) -> float:
    """Return a smooth negative reward for occupying arena boundary zones."""
    if arena_width <= 0.0 or arena_height <= 0.0:
        raise ValueError("arena dimensions must be positive")
    if boundary_zone_fraction <= 0.0 or boundary_penalty_scale <= 0.0:
        return 0.0

    boundary_zone_width = min(arena_width, arena_height) * boundary_zone_fraction
    if boundary_zone_width <= 0.0:
        return 0.0

    nearest_boundary_distance = min(
        x,
        arena_width - x,
        y,
        arena_height - y,
    )
    if nearest_boundary_distance >= boundary_zone_width:
        return 0.0

    proximity = 1.0 - (nearest_boundary_distance / boundary_zone_width)
    return -boundary_penalty_scale * proximity
