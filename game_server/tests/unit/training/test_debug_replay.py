import json

from training.debug_replay import write_debug_episode


def test_write_debug_episode_creates_json_and_html(tmp_path):
    frames = [
        {
            "tick": 1,
            "agent": {"id": "rl-agent", "x": 1000.0, "y": 1000.0},
            "projectiles": [
                {
                    "id": "projectile-1",
                    "x": 1100.0,
                    "y": 1000.0,
                    "is_threat": True,
                    "risk": 0.5,
                }
            ],
        }
    ]

    write_debug_episode(output_dir=tmp_path, episode_index=0, frames=frames)

    saved = json.loads((tmp_path / "episode-000.json").read_text(encoding="utf-8"))
    html = (tmp_path / "episode-000.html").read_text(encoding="utf-8")
    assert saved[0]["projectiles"][0]["is_threat"] is True
    assert "RL Dodge Debug Replay" in html
