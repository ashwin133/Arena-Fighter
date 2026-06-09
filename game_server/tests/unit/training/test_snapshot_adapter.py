from app.room.bot_models import BotControlOutput
from app.room.round_phase import RoundPhase
from training.snapshot_adapter import (
    control_output_to_input_message,
    extract_observation_inputs,
)


def _snapshot(
    *,
    tick: int = 10,
    phase: str = "active",
    players: list | None = None,
    projectiles: list | None = None,
) -> dict:
    return {
        "type": "snapshot",
        "tick": tick,
        "phase": phase,
        "players": players or [],
        "projectiles": projectiles or [],
    }


def test_extract_pulls_agent_from_players_by_id():
    snap = _snapshot(
        players=[
            {
                "id": "rl-agent",
                "x": 100.0,
                "y": 200.0,
                "vx": 12.0,
                "vy": -13.0,
                "gun_angle": 1.5,
            },
            {"id": "bot-1", "x": 300.0, "y": 400.0, "gun_angle": 0.5},
        ]
    )
    out = extract_observation_inputs(snap, own_player_id="rl-agent")
    assert out["own_x"] == 100.0
    assert out["own_y"] == 200.0
    assert out["own_gun_angle"] == 1.5
    assert out["own_vel_x"] == 12.0
    assert out["own_vel_y"] == -13.0
    assert out["opponents"] == [(300.0, 400.0, 0.5)]


def test_extract_handles_missing_agent():
    snap = _snapshot(players=[{"id": "bot-1", "x": 1.0, "y": 2.0, "gun_angle": 0.0}])
    out = extract_observation_inputs(snap, own_player_id="rl-agent")
    assert out["own_x"] == 0.0
    assert out["own_y"] == 0.0
    assert out["own_vel_x"] == 0.0
    assert out["own_vel_y"] == 0.0
    assert out["opponents"] == [(1.0, 2.0, 0.0)]


def test_extract_projectiles_with_velocity():
    snap = _snapshot(
        projectiles=[
            {
                "id": "p1",
                "owner_id": "bot-1",
                "x": 50.0,
                "y": 60.0,
                "vx": 7.0,
                "vy": -8.0,
            },
            {
                "id": "p2",
                "owner_id": "bot-2",
                "x": 10.0,
                "y": 20.0,
                "vx": -3.0,
                "vy": 4.0,
            },
        ],
    )
    out = extract_observation_inputs(snap, own_player_id="rl-agent")
    assert out["projectiles"] == [
        (50.0, 60.0, 7.0, -8.0),
        (10.0, 20.0, -3.0, 4.0),
    ]


def test_extract_projectiles_defaults_missing_velocity_to_zero():
    snap = _snapshot(
        projectiles=[
            {"id": "p1", "owner_id": "bot-1", "x": 50.0, "y": 60.0},
        ],
    )
    out = extract_observation_inputs(snap, own_player_id="rl-agent")
    assert out["projectiles"] == [(50.0, 60.0, 0.0, 0.0)]


def test_extract_decodes_phase():
    for phase_str, expected in [
        ("waiting", RoundPhase.WAITING),
        ("active", RoundPhase.ACTIVE),
        ("round_end", RoundPhase.ROUND_END),
        ("countdown", RoundPhase.COUNTDOWN),
    ]:
        out = extract_observation_inputs(_snapshot(phase=phase_str), "rl-agent")
        assert out["phase"] == expected


def test_extract_defaults_when_fields_missing():
    out = extract_observation_inputs({}, "rl-agent")
    assert out["tick"] == 0
    assert out["phase"] == RoundPhase.WAITING
    assert out["opponents"] == []
    assert out["projectiles"] == []


def test_control_output_to_input_message_wire_format():
    ctrl = BotControlOutput(move_x=0.5, move_y=-0.5, fire=True)
    msg = control_output_to_input_message(ctrl, seq=42)
    assert msg == {
        "type": "input",
        "seq": 42,
        "move": {"x": 0.5, "y": -0.5},
        "fire": True,
    }
