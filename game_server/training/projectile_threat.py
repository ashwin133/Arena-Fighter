"""Projectile trajectory threat analysis for RL evaluation and shaping."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ProjectileThreat:
    """Computed threat geometry for one projectile relative to the agent."""

    projectile_id: str
    owner_id: str
    distance: float
    time_to_closest_approach: float
    closest_approach_distance: float
    time_to_impact: float | None
    incoming: bool
    is_threat: bool
    risk: float


def analyze_projectile_threat(
    *,
    projectile_id: str,
    owner_id: str,
    agent_x: float,
    agent_y: float,
    agent_vel_x: float,
    agent_vel_y: float,
    projectile_x: float,
    projectile_y: float,
    projectile_vel_x: float,
    projectile_vel_y: float,
    hit_radius: float,
    horizon_seconds: float,
) -> ProjectileThreat:
    """Return closest-approach and impact estimates for one projectile.

    All coordinates are in world units. Relative motion is measured from the
    agent frame: ``relative_position + relative_velocity * t``.
    """
    if hit_radius <= 0.0:
        raise ValueError("hit_radius must be positive")
    if horizon_seconds <= 0.0:
        raise ValueError("horizon_seconds must be positive")

    rel_x = projectile_x - agent_x
    rel_y = projectile_y - agent_y
    rel_vx = projectile_vel_x - agent_vel_x
    rel_vy = projectile_vel_y - agent_vel_y
    distance = math.hypot(rel_x, rel_y)
    relative_speed_sq = rel_vx * rel_vx + rel_vy * rel_vy

    if relative_speed_sq <= 1e-12:
        return ProjectileThreat(
            projectile_id=projectile_id,
            owner_id=owner_id,
            distance=distance,
            time_to_closest_approach=0.0,
            closest_approach_distance=distance,
            time_to_impact=0.0 if distance <= hit_radius else None,
            incoming=distance <= hit_radius,
            is_threat=distance <= hit_radius,
            risk=1.0 if distance <= hit_radius else 0.0,
        )

    closing_dot = rel_x * rel_vx + rel_y * rel_vy
    incoming = closing_dot < 0.0 or distance <= hit_radius
    raw_t_closest = -closing_dot / relative_speed_sq
    t_closest = max(0.0, raw_t_closest)
    closest_x = rel_x + rel_vx * t_closest
    closest_y = rel_y + rel_vy * t_closest
    closest_distance = math.hypot(closest_x, closest_y)
    time_to_impact = _solve_time_to_impact(
        rel_x=rel_x,
        rel_y=rel_y,
        rel_vx=rel_vx,
        rel_vy=rel_vy,
        hit_radius=hit_radius,
    )
    is_threat = (
        incoming
        and t_closest <= horizon_seconds
        and closest_distance <= hit_radius
    )
    risk = _risk_score(
        is_threat=is_threat,
        closest_approach_distance=closest_distance,
        hit_radius=hit_radius,
        time_to_closest_approach=t_closest,
        horizon_seconds=horizon_seconds,
    )

    return ProjectileThreat(
        projectile_id=projectile_id,
        owner_id=owner_id,
        distance=distance,
        time_to_closest_approach=t_closest,
        closest_approach_distance=closest_distance,
        time_to_impact=time_to_impact,
        incoming=incoming,
        is_threat=is_threat,
        risk=risk,
    )


def _solve_time_to_impact(
    *,
    rel_x: float,
    rel_y: float,
    rel_vx: float,
    rel_vy: float,
    hit_radius: float,
) -> float | None:
    c = rel_x * rel_x + rel_y * rel_y - hit_radius * hit_radius
    if c <= 0.0:
        return 0.0

    a = rel_vx * rel_vx + rel_vy * rel_vy
    b = 2.0 * (rel_x * rel_vx + rel_y * rel_vy)
    discriminant = b * b - 4.0 * a * c
    if a <= 1e-12 or discriminant < 0.0:
        return None

    sqrt_discriminant = math.sqrt(discriminant)
    roots = [
        (-b - sqrt_discriminant) / (2.0 * a),
        (-b + sqrt_discriminant) / (2.0 * a),
    ]
    valid_roots = [root for root in roots if root >= 0.0]
    if not valid_roots:
        return None
    return min(valid_roots)


def _risk_score(
    *,
    is_threat: bool,
    closest_approach_distance: float,
    hit_radius: float,
    time_to_closest_approach: float,
    horizon_seconds: float,
) -> float:
    if not is_threat:
        return 0.0
    distance_risk = 1.0 - min(1.0, closest_approach_distance / hit_radius)
    time_risk = 1.0 - min(1.0, time_to_closest_approach / horizon_seconds)
    return max(0.0, distance_risk * time_risk)
