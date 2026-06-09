"""Debug replay artifacts for inspecting projectile dodge failures."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from training.arena_env import RL_AGENT_ID, ArenaEnv
from training.projectile_threat import analyze_projectile_threat


def build_debug_frame(env: ArenaEnv) -> dict[str, Any]:
    """Build one annotated replay frame from the current env state."""
    if env._state is None:
        return {"tick": 0, "agent": None, "projectiles": []}

    agent = env._state.players.get(RL_AGENT_ID)
    if agent is None:
        return {"tick": env._state.tick, "agent": None, "projectiles": []}

    hit_radius = env._combat.player_radius + env._combat.projectile_radius
    projectiles: list[dict[str, Any]] = []
    for projectile in env._state.projectiles:
        threat = analyze_projectile_threat(
            projectile_id=projectile.projectile_id,
            owner_id=projectile.owner_id,
            agent_x=agent.x,
            agent_y=agent.y,
            agent_vel_x=agent.vel_x,
            agent_vel_y=agent.vel_y,
            projectile_x=projectile.x,
            projectile_y=projectile.y,
            projectile_vel_x=projectile.vx,
            projectile_vel_y=projectile.vy,
            hit_radius=hit_radius,
            horizon_seconds=env._config.threat_horizon_seconds,
        )
        projectiles.append(
            {
                "id": projectile.projectile_id,
                "owner_id": projectile.owner_id,
                "x": projectile.x,
                "y": projectile.y,
                "vx": projectile.vx,
                "vy": projectile.vy,
                "incoming": threat.incoming,
                "is_threat": threat.is_threat,
                "risk": threat.risk,
                "closest_approach_distance": threat.closest_approach_distance,
                "time_to_impact": threat.time_to_impact,
            }
        )

    return {
        "tick": env._state.tick,
        "phase": str(env._state.phase),
        "agent": {
            "id": agent.player_id,
            "x": agent.x,
            "y": agent.y,
            "vx": agent.vel_x,
            "vy": agent.vel_y,
            "score": agent.score,
        },
        "projectiles": projectiles,
    }


def write_debug_episode(
    *,
    output_dir: Path,
    episode_index: int,
    frames: list[dict[str, Any]],
) -> None:
    """Write JSON and HTML replay artifacts for one episode."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"episode-{episode_index:03d}"
    json_path = output_dir / f"{stem}.json"
    html_path = output_dir / f"{stem}.html"
    json_path.write_text(json.dumps(frames, indent=2), encoding="utf-8")
    html_path.write_text(_render_html(frames), encoding="utf-8")


def _render_html(frames: list[dict[str, Any]]) -> str:
    payload = json.dumps(frames)
    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>RL Dodge Debug Replay</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #111; color: #eee; }}
    canvas {{ background: #1f2937; border: 1px solid #475569; }}
    .controls {{ margin: 12px 0; }}
  </style>
</head>
<body>
  <h1>RL Dodge Debug Replay</h1>
  <div class="controls">
    <button id="prev">Prev</button>
    <button id="next">Next</button>
    <span id="label"></span>
  </div>
  <canvas id="arena" width="700" height="700"></canvas>
  <script>
    const frames = {payload};
    let index = 0;
    const canvas = document.getElementById("arena");
    const ctx = canvas.getContext("2d");
    const label = document.getElementById("label");
    function scale(value) {{ return value / 2000 * canvas.width; }}
    function draw() {{
      const frame = frames[index] || {{}};
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (frame.agent) {{
        ctx.fillStyle = "#38bdf8";
        ctx.beginPath();
        ctx.arc(scale(frame.agent.x), scale(frame.agent.y), 8, 0, Math.PI * 2);
        ctx.fill();
      }}
      for (const p of frame.projectiles || []) {{
        ctx.fillStyle = p.is_threat ? "#ef4444" : "#fbbf24";
        ctx.beginPath();
        ctx.arc(scale(p.x), scale(p.y), p.is_threat ? 5 : 3, 0, Math.PI * 2);
        ctx.fill();
        if (p.is_threat && frame.agent) {{
          ctx.strokeStyle = "rgba(239, 68, 68, 0.4)";
          ctx.beginPath();
          ctx.moveTo(scale(p.x), scale(p.y));
          ctx.lineTo(scale(frame.agent.x), scale(frame.agent.y));
          ctx.stroke();
        }}
      }}
      label.textContent = `frame ${{index + 1}}/${{frames.length}} tick=${{frame.tick ?? 0}}`;
    }}
    document.getElementById("prev").onclick = () => {{ index = Math.max(0, index - 1); draw(); }};
    document.getElementById("next").onclick = () => {{ index = Math.min(frames.length - 1, index + 1); draw(); }};
    draw();
  </script>
</body>
</html>
"""
