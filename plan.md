# Projectile + Score Persistence Plan

Last updated: 2026-02-12

## Goal
Implement server-authoritative projectile hit penalties, projectile lifetime+bounce behavior, minute-round score persistence, score history retrieval, and UI score visibility (top 5 + current player).

## Requirements Breakdown
- Projectile hit removes a point from the hit player.
- Self-hit is allowed (owner can be hit by their own projectile).
- Projectile disappears immediately on hit.
- Projectile remains active for a configurable lifetime (default 5 seconds).
- Projectile bounces off arena boundaries.
- UI shows leaderboard: top 5 players plus current player.
- Every minute, the round resets and each active player's score is saved to DB.
- Player can request and view previous saved scores.

## Execution Steps
- [x] Step 1: Capture implementation plan and progress tracking.
- [x] Step 2: Backend persistence/API
  - [x] Add `PlayerScore` model + migration.
  - [x] Add service endpoint to ingest minute-round score snapshots.
  - [x] Add authenticated endpoint for current user score history.
  - [x] Add backend unit/migration tests.
- [x] Step 3: Game server combat + reporting
  - [x] Add projectile lifetime config.
  - [x] Implement projectile boundary bounce.
  - [x] Allow self-hit and apply target-only score penalty.
  - [x] Capture round-end scores before reset and report asynchronously to backend.
  - [x] Add/adjust game server unit tests.
- [x] Step 4: Client UI updates
  - [x] Render top 5 + current player leaderboard from snapshot data.
  - [x] Add score-history request action and visible history list.
  - [x] Add/adjust client unit tests.
- [x] Step 5: Quality gates + docs
  - [x] Run formatting/lint/type-check/tests for all touched components.
  - [x] Update `.ai_agents/task.md` and `.ai_agents/understanding.md` with final architecture and behavior changes.

## Risks / Mitigations
- Async score reporting could block simulation if awaited in tick loop.
  - Mitigation: fire-and-forget background tasks with graceful shutdown flush.
- New DB schema must stay migration-safe across sqlite/postgres tests.
  - Mitigation: migration unit/integration assertions for new table.
- Leaderboard logic may hide current user when outside top 5.
  - Mitigation: explicit UI rule to append current user row when absent.

## Validation Summary
- Backend: `ruff check`, `pyrefly check`, `pytest tests/unit` all passing.
- Game server: `ruff check`, `pyrefly check`, `pytest tests/unit` all passing.
- Client: `npm run lint`, `npm run test:unit` passing.
