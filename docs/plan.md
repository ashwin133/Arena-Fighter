# Project Plan: Rotating Guns, Projectiles, Scoring, Rounds

> Historical delivery plan: these phases are implemented. Current work is tracked
> in `.ai_agents/task.md`.

This plan outlines the incremental PRs needed to add rotating guns,
projectiles, scoring, and round resets.

PR1: Server data model + settings
- Add settings in `game_server/app/settings.py`:
  - `gun_rotation_speed_deg_per_sec` (or radians)
  - `fire_cooldown_seconds`
  - `projectile_speed`
  - `projectile_radius`
  - `round_length_seconds`
- Extend `Player` with `gun_angle`, `score`, `last_fire_time`.
- Add a `Projectile` model (position, velocity, owner_id, created_at).
- Extend snapshot schema to include `gun_angle`, `score`, and `projectiles`.
- Add unit tests for settings defaults and snapshot schema changes.

PR2: Server sim logic (projectiles + scoring + round reset)
- Rotate `gun_angle` at constant speed.
- Spawn a projectile only when fire input is held and cooldown elapsed.
- Move projectiles; remove when outside arena bounds.
- Check projectile-player collisions (ignore owner).
- On hit: owner score += 1; hit player score -= 1 (floor at 0).
- Round timing:
  - Track `round_end_at` or `elapsed_round_time` in `RoomState`.
  - On round end: reset scores to 0, clear projectiles, reset positions, reset timers.
- Unit tests:
  - Projectile motion and removal on bounds.
  - Collision awards shooter only.
  - Round reset clears scores and projectiles.

PR3: Client rendering
- Render gun as a rotated bar anchored to player position using `gun_angle`.
- Render projectiles as small circles.
- Display scores (simple overlay list).
- Update the client protocol schemas and Canvas renderer to include new snapshot fields.

PR4: Polish + integration tests
- Add a game server integration test validating projectiles + scoring.
- Update docs for new behavior and tunable settings.

Practical considerations
- Collision: simple circle-vs-circle (player radius + projectile radius).
- Projectile volume: cap lifetime or max bullets per player to prevent runaway growth.
- Snapshot size: enforce removal on bounds or after max lifetime to keep payloads small.
- Determinism: all sim logic stays server-side; client only renders.
- Score clamping at 0 prevents negative scores when hit penalties apply.
