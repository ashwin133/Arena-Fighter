"""Adapters between server protocol payloads and RL observation primitives.

The WebSocket visualization path receives `SnapshotMessage` dicts from the
game server. ObservationBuilder consumes plain tuples — these helpers
bridge the two without coupling the training package to FastAPI/pydantic.
"""

from __future__ import annotations

from typing import Any

from app.room.bot_models import BotControlOutput
from app.room.round_phase import RoundPhase


def extract_observation_inputs(
    snapshot: dict[str, Any], own_player_id: str
) -> dict[str, Any]:
    """Pull the primitives ObservationBuilder.build needs out of a snapshot.

    Returns a dict with keys: own_x, own_y, own_gun_angle, own_vel_x,
    own_vel_y, opponents, projectiles, tick, phase. Opponents are everyone
    in `players` except the agent. Projectiles include position and velocity,
    with zero velocity defaults for older snapshots that do not carry `vx`/`vy`.
    """
    own_x = 0.0
    own_y = 0.0
    own_gun_angle = 0.0
    own_vel_x = 0.0
    own_vel_y = 0.0
    opponents: list[tuple[float, float, float]] = []
    for player in snapshot.get("players", []):
        if player["id"] == own_player_id:
            own_x = float(player["x"])
            own_y = float(player["y"])
            own_gun_angle = float(player.get("gun_angle", 0.0))
            own_vel_x = float(player.get("vx", 0.0))
            own_vel_y = float(player.get("vy", 0.0))
            continue
        opponents.append(
            (
                float(player["x"]),
                float(player["y"]),
                float(player.get("gun_angle", 0.0)),
            )
        )

    projectiles: list[tuple[float, float, float, float]] = [
        (
            float(p["x"]),
            float(p["y"]),
            float(p.get("vx", 0.0)),
            float(p.get("vy", 0.0)),
        )
        for p in snapshot.get("projectiles", [])
    ]

    phase_str = snapshot.get("phase", "waiting")
    phase = RoundPhase(phase_str)

    return {
        "own_x": own_x,
        "own_y": own_y,
        "own_gun_angle": own_gun_angle,
        "own_vel_x": own_vel_x,
        "own_vel_y": own_vel_y,
        "opponents": opponents,
        "projectiles": projectiles,
        "tick": int(snapshot.get("tick", 0)),
        "phase": phase,
    }


def control_output_to_input_message(
    control: BotControlOutput, seq: int
) -> dict[str, Any]:
    """Wrap a BotControlOutput in the InputMessage wire format."""
    return {
        "type": "input",
        "seq": seq,
        "move": {"x": control.move_x, "y": control.move_y},
        "fire": control.fire,
    }
