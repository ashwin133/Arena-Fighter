# Task Log — .ai_agents/task.md

This file records tasks and progress. Update after any meaningful step.

Current plan (phases)
- Phase 0: Scaffold repo, docker-compose, nginx routing, health endpoints.
- Phase 1: Backend auth + migrations + /runs create.
- Phase 2: Game server WS handshake + dummy tick loop + dummy snapshots.
- Phase 3: Browser client: login UI, play button, WS connect, render circles.
- Phase 4: Real sim: movement + bullets + obstacles + collisions.
- Phase 5: Bots + win/lose + post results to backend + leaderboard page.

Progress log
- [2025-12-29] Phase 0 — started
  - Created plan for scaffolding and deliverables.
  - To do:
    - Add docker-compose.yml (postgres, backend, game_server, nginx).
    - Create nginx conf for /api and /ws with upgrade headers.
    - Create backend FastAPI skeleton with /api/health.
    - Create game_server FastAPI skeleton with /health and /ws echo.
    - Add README with exact commands.
  - Status: in-progress (planning; await owner approval before implementing).

- [2025-12-29] Created .ai_agents/ scaffolding
  - Files added: `coding_guidelines.md`, `understanding.md`, `task.md`, `agents.md`.
  - Next: plan Phase 0 (scaffold) with owner approval before implementation.

Note: A Phase 0 scaffold was drafted earlier but later reverted by the repository owner. The files created in that draft were removed; the repo currently does not contain the Phase 0 scaffold artifacts.

Next actions
- Await explicit user approval to implement Phase 0 scaffold files and docker-compose.

- [2025-12-29] Added multiplayer/mixed matches note to understanding.md
  - Updated `.ai_agents/understanding.md` to describe human player support, `POST /api/runs/{run_id}/join`, `mode` and `max_players`, and snapshot changes to include `players` list.
  - Added task `Support human/mixed matches` to todo list (not-started).

- [2025-12-29] Expanded understanding.md with API schemas and JWT details
  - Added concrete request/response schemas for `POST /api/runs` and `POST /api/runs/{run_id}/join`.
  - Documented the recommended `game_token` JWT claims and `X-SERVICE-SECRET` header for run completion.
  - Added notes about spectators and environment variables.
  - Status: completed (documentation update).

- [2025-12-29] Audited `.ai_agents/understanding.md` for consistency
  - Normalized inter-service secret naming to `SERVICE_SECRET` and clarified `X-SERVICE-SECRET` header usage.
  - Added `Last updated` timestamp and noted the presence of top-level `agents.md` and `README.md` for humans and scanners.
  - Status: completed (audit).

- [2025-12-29] Synced helper docs after manual revert
  - Removed duplicate log entries and clarified Task/Next actions to match repository state after Phase 0 draft was reverted.
  - Status: completed.

- [2025-12-29] Added architecture docs
  - Created `docs/system-architecture.md` and per-module docs under `docs/` (backend, game_server, client, nginx, database, protocol, devops, security).
  - Purpose: give a clear modular breakdown and implementation notes for each component.
  - Status: completed.

How to update this file
- For each task or subtask:
  - Add a timestamped entry with short status and next steps.
  - Keep entries concise.

Ownership & Handover
- Any agent taking over must read .ai_agents/agents.md first, then this file, then understanding.md.
