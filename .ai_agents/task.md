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
- Implement Phase 1: backend auth (`register/login/me`), JWT issuance, and start DB schema/migrations.
- Expand docker-compose with Postgres/game_server/nginx when ready.
- Keep CI green; extend tests as new endpoints land.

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

- [2025-12-30] Added type hint requirement note and typed health endpoint
  - Updated `backend/app/main.py` health endpoint to include an explicit return type hint.
  - Noted in `backend/README.md` that backend code should use explicit type hints.
  - Status: completed.

- [2025-12-30] Health endpoint now reads version from pyproject
  - `/api/health` pulls the version from `pyproject.toml` via `get_app_version`, with `APP_VERSION` env override and a metadata fallback.
  - Documented version sourcing in `backend/README.md`.
  - Status: completed.

- [2025-12-30] Added backend container scaffold
  - Added `backend/Dockerfile` and `.dockerignore` for running the FastAPI service in Docker.
  - Documented build/run commands in `backend/README.md`.
  - Status: completed.

- [2025-12-30] Fixed Docker build context
  - Updated `backend/Dockerfile` to drop `uv.lock` from COPY since the file is absent, fixing build failure.
  - Status: completed.

- [2025-12-30] Added backend docker-compose
  - Added `backend/docker-compose.yml` for building/running the backend via `docker compose up --build`.
  - Documented the compose command in `backend/README.md`.
  - Status: completed.

- [2025-12-30] Added root docker-compose for multi-service orchestration
  - Added root-level `docker-compose.yml` with the backend service; intended to expand with game_server/nginx/etc. later.
  - Documented usage in root `README.md`.
  - Status: completed.

- [2025-12-30] Added Docker-backed integration test
  - Added `backend/tests/test_health_live.py`, which hits a running backend container (gated by `BACKEND_DOCKER_TESTS=1` and optional `BACKEND_BASE_URL`).
  - Documented how to run the integration test in `backend/README.md`.
  - Status: completed.

- [2025-12-30] Switched Docker integration test to docker marker
  - Updated `test_health_live.py` to use `@pytest.mark.docker` instead of env-based skip; run with `pytest -m docker`.
  - Updated `backend/README.md` to reflect the new invocation.
  - Status: completed.

- [2025-12-30] Restructured backend tests into unit/integration
  - Moved unit health test to `backend/tests/unit/test_health.py` and docker-backed test to `backend/tests/integration/test_health_live.py`.
  - Updated `backend/README.md` with the new path and a note on running unit-only tests via `-m \"not docker\"`.
  - Status: completed.

- [2025-12-30] Added CI workflow with uv
  - Created `.github/workflows/ci.yml` to run ruff format/check, mypy, and pytest `-m \"not docker\"` on Python 3.13 using uv for installs.
  - Updated Poe tasks in `backend/pyproject.toml` to add `tests` (excluding docker) and a docker-marked integration task.
  - Status: completed.

- [2025-12-30] Extended CI to run docker-marked integration tests
  - CI now builds/starts the backend container via root docker-compose, waits for /api/health, runs `pytest -m docker tests/integration`, and tears down.
  - Status: completed.

- [2025-12-30] Refactored CI into clearer jobs
  - Split CI into `lint-test` (ruff, mypy, pytest -m \"not docker\") and `integration` (build/start backend via compose, wait for health, run docker-marked tests, then down).
  - Simplified compose usage to avoid relative path hacks.
  - Status: completed.

- [2025-12-30] Fixed docker-compose validation error
  - Set `environment: {}` in root `docker-compose.yml` to satisfy compose schema when no env vars are provided.
  - Status: completed.

- [2025-12-30] Swapped CI commands to poe tasks and added compose helpers
  - Added poe tasks for format-check, compose build/up/down, and wired CI steps to use `uv run poe ...` instead of raw commands.
  - Updated CI workflow accordingly while keeping the two-job structure (lint-test, integration).
  - Status: completed.

- [2025-12-30] Fixed mypy stub issue for requests
  - Added `types-requests` to backend dev dependencies to satisfy mypy for integration tests using requests.
  - Status: completed.

- [2025-12-30] Registered pytest markers
  - Added `docker` and `integration` markers to `backend/pyproject.toml` under `tool.pytest.ini_options` for marker registration.
  - Status: completed.

- [2025-12-30] Updated READMEs for current backend state
  - Backend README now documents uv/poe commands, docker usage, and test markers; root README quickstart reflects runnable backend POC and test/compose commands.
  - Status: completed.

- [2025-12-30] Simplified root README quickstart commands
  - Updated quickstart to use `uv run poe` tasks (no manual uv pip install/venv activation).
  - Status: completed.

- [2025-12-31] Enforced uv lock usage across CI and Docker
  - Added `uv lock --check` to CI to ensure lock freshness; installs use `uv pip install --system -e .` (uv.lock checked but not consumed directly due to tool limits).
  - Documented lockfile enforcement note in `backend/README.md`.
  - Status: completed.

- [2025-12-31] Added backend settings and DB scaffolding
  - Introduced `app/config.py` for env-driven settings (DATABASE_URL, DB_ECHO) and `app/db.py` with async engine/session, Base, and shutdown disposal.
  - Added SQLAlchemy + async drivers to dependencies and refreshed `uv.lock`.
  - Added unit tests for settings and DB session type; documented DB config in `backend/README.md`.
  - Status: in-progress (auth endpoints next).

- [2026-01-02] Added logging config and auth scaffold with tests
  - Added centralized logging configuration with env-driven log level and unit tests.
  - Added `/api/auth` routes (register/login/me) with JWT issuance, password hashing, and integration tests using a temp SQLite DB.
  - Swapped type checking to PyreFly in tooling/CI; updated dependencies (passlib, pyjwt, email-validator).
  - Status: in-progress (extend auth, refine observability).

- [2026-01-01] Refactored Alembic env and added migration test
  - Simplified Alembic `env.py` to use `get_settings`, async engine, and `Base` metadata with model auto-import; removed stale test table ops from the initial users migration.
  - Added integration test `tests/integration/test_migrations.py` to run `alembic upgrade head` against a temp SQLite DB and assert the `users` table exists with expected columns.
  - Status: in-progress (auth endpoints next).

- [2026-01-01] Added Postgres service to docker-compose
  - Updated root `docker-compose.yml` with a Postgres 16 service and wired backend `DATABASE_URL` to it; added pgdata volume.
  - Updated root README Docker notes for Postgres.
  - Status: in-progress (auth endpoints next).

- [2026-01-02] Added Postgres migration integration test
  - Added `tests/integration/test_migrations_postgres.py` marked `docker` to run Alembic against a Postgres URL (defaults to localhost:5432) and assert the `users` table exists.
  - Status: in-progress (auth endpoints next).

How to update this file
- For each task or subtask:
  - Add a timestamped entry with short status and next steps.
  - Keep entries concise.
  - Update understanding.md to update knowledge
  - Update info in docs/ as design becomes more concrete

Ownership & Handover
- Any agent taking over must read .ai_agents/agents.md first, then this file, then understanding.md.

- [2026-01-18] Added SQLAlchemy model/DB linkage note
  - Added `learnings/sqlalchemy-models-and-db.md` to explain how models, the DB, and Alembic relate.
  - Ignored `learnings/` in `.gitignore` per request.
  - Status: completed.

- [2026-01-18] Expanded learning note on databases and migrations
  - Added database type overview plus ORM/SQLAlchemy/Alembic explanations.
  - Improved headings and readability in `learnings/sqlalchemy-models-and-db.md`.
  - Status: completed.

- [2026-01-18] Documented Docker data persistence
  - Added a note explaining Postgres data persistence via the `pgdata` volume.
  - Status: completed.

- [2026-01-18] Noted planned /api/runs endpoint in learning doc
  - Added a short `/api/runs` summary and marked it as future PR work.
  - Status: completed.

- [2026-01-18] Removed /api/runs note from learnings
  - Per request, the planned /api/runs summary is not stored in learnings docs.
  - Status: completed.

- [2026-01-18] Added DATABASE_URL format note to learnings
  - Documented connection string format with Postgres/SQLite examples.
  - Status: completed.

- [2026-01-18] Added docstrings to auth routes
  - Documented register/login/me handlers in `backend/app/routes/auth.py`.
  - Status: completed.

- [2026-01-18] Documented HTTPS/TLS TODO
  - Added a note in `docs/security.md` that HTTPS/TLS termination and `wss://` need to be implemented for production.
  - Status: completed.

- [2026-01-18] Added debug DB URL endpoint
  - Added `/debug/db/debug/url` to return the configured DATABASE_URL for debugging.
  - Status: completed.

- [2026-01-18] Added docker-backed auth integration test
  - Added `backend/tests/integration/test_auth_live.py` to validate auth endpoints against a running container.
  - Status: completed.

- [2026-01-18] Added engine overview to learnings
  - Documented engines, async engines, and connections in `learnings/sqlalchemy-models-and-db.md`.
  - Status: completed.

- [2026-01-18] Extended auth live test for DB URL
  - Added assertion in `backend/tests/integration/test_auth_live.py` to validate the debug DB URL response.
  - Status: completed.

- [2026-01-18] Added cleanup to docker auth test
  - Added optional Postgres cleanup for created user in `backend/tests/integration/test_auth_live.py`.
  - Status: completed.

- [2026-01-18] Guarded auth test cleanup by record presence
  - Updated `backend/tests/integration/test_auth_live.py` to delete only if the user row exists.
  - Status: completed.

- [2026-01-18] Added SQL cheatsheet to learnings
  - Added a quick SQL reference section in `learnings/sqlalchemy-models-and-db.md`.
  - Status: completed.

- [2026-01-18] Stabilized docker auth integration test
  - Ensured migrations run before auth live test and decoupled expected DB URL from host `DATABASE_URL`.
  - Cleanup now targets the host-accessible DB URL.
  - Status: completed.

- [2026-01-18] Simplified auth live DB URL assertion
  - Updated `backend/tests/integration/test_auth_live.py` to assert a Postgres URL prefix instead of a full URL match.
  - Status: completed.

- [2026-01-18] Guarded auth integration test against invalid DATABASE_URL
  - Added a fallback in `backend/tests/integration/test_auth.py` to ensure a parseable DB URL during import.
  - Status: completed.

- [2026-01-18] Moved auth test to unit suite
  - Moved `backend/tests/integration/test_auth.py` to `backend/tests/unit/test_auth.py` since it doesn't require Docker.
  - Status: completed.

- [2026-01-18] Forced auth unit tests to use SQLite
  - Set `DATABASE_URL` to SQLite in `backend/tests/unit/test_auth.py` to ensure unit tests use a local DB.
  - Status: completed.

- [2026-01-18] Fixed CI compose build for backend
  - Switched backend service in `docker-compose.yml` back to `build` context to avoid pulling a non-existent image in CI.
  - Status: completed.

- [2026-01-18] Added Postgres readiness wait in CI
  - Added a pg_isready loop in `.github/workflows/ci.yml` before backend health checks.
  - Status: completed.

- [2026-01-18] Fixed CI DATABASE_URL for integration tests
  - Set `DATABASE_URL` for integration tests in `.github/workflows/ci.yml` to avoid empty URL parsing errors.
  - Status: completed.

- [2026-01-18] Clarified docker compose command in root README
  - Updated the Docker quickstart line to show backend + Postgres startup in one command.
  - Status: completed.

- [2026-01-18] Switched backend settings to pydantic-settings
  - Replaced env parsing with `BaseSettings` in `app/backend_config.py` and added `pydantic-settings` dependency.
  - Updated backend README to point at the new settings file.
  - Status: completed.

- [2026-01-18] Expanded Alembic README
  - Added usage notes, URL resolution behavior, and common migration commands.
  - Status: completed.

- [2026-01-18] Wired Alembic URL to settings
  - Updated `backend/alembic/env.py` to resolve the DB URL via `app.backend_config.get_settings`.
  - Status: completed.

- [2026-01-18] Documented Alembic Mako template
  - Noted that `alembic/script.py.mako` is the template used for new migrations.
  - Status: completed.

- [2026-01-18] Guarded Alembic URL resolution
  - Refactored `_configured_url` in `backend/alembic/env.py` to use guard clauses.
  - Status: completed.

- [2026-01-18] Added Alembic helper docstring
  - Documented `_configure_and_run` in `backend/alembic/env.py`.
  - Status: completed.

- [2026-01-18] Clarified Alembic run_sync usage
  - Added a comment explaining why `run_sync` is used in `backend/alembic/env.py`.
  - Status: completed.

- [2026-01-18] Explained Base usage in DB setup
  - Added a brief comment on why `Base` is declared in `backend/app/db/setup_db.py`.
  - Status: completed.

- [2026-01-18] Documented engine/pool/connection relationship
  - Added a short explanation in `backend/README.md` about how engine, driver, pool, and connections relate.
  - Status: completed.

- [2026-01-18] Clarified async driver and engine descriptions
  - Expanded `backend/README.md` to define the async driver and engine roles.
  - Status: completed.

- [2026-01-18] Noted multiple engines behavior
  - Added a note to `backend/README.md` about using multiple engines in one process.
  - Status: completed.

- [2026-01-18] Documented ORM mapping basics
  - Added README notes on ORM-mapped attributes and `__tablename__`.
  - Status: completed.

- [2026-01-18] Added ORM-mapped class note
  - Documented what an ORM-mapped class represents in `backend/README.md`.
  - Status: completed.

- [2026-01-18] Added ORM instance creation note
  - Added a README note on adding ORM instances to a session and committing.
  - Status: completed.

- [2026-01-18] Documented adding ORM model classes
  - Added a README note on subclassing `Base`, defining `__tablename__`, and exporting models for Alembic.
  - Status: completed.

- [2026-01-18] Added user model length constants
  - Introduced readable constants for ID, email, and password hash lengths in `backend/app/db/models/user.py`.
  - Status: completed.

- [2026-01-18] Added health response model
  - Defined a Pydantic response model for `GET /api/health` in `backend/app/routes/health.py`.
  - Status: completed.

- [2026-01-18] Refactored auth security helpers into a class
  - Replaced free functions in `backend/app/auth/security.py` with `AuthSecurity` static methods and updated usages.
  - Status: completed.

- [2026-01-18] Moved DB URL debug route into health router
  - Removed `backend/app/routes/debug_db.py` and added `/debug/db/url` to `backend/app/routes/health.py`.
  - Status: completed.

- [2026-01-18] Renamed auth helper class
  - Renamed `AuthSecurity` to `Encrypter` and updated usages in auth routes.
  - Status: completed.

- [2026-01-18] Renamed auth helper module
  - Moved `backend/app/auth/security.py` to `backend/app/auth/encrypter.py` and updated imports.
  - Status: completed.

- [2026-01-18] Split auth helpers into two classes
  - Created `JwtHandler` for JWT encode/decode and kept `Encrypter` for hashing.
  - Updated auth routes to use the new class split.
  - Status: completed.

- [2026-01-18] Extracted auth helpers module
  - Moved auth helper functions into `backend/app/auth/helpers.py` and slimmed `backend/app/routes/auth.py`.
  - Status: completed.

- [2026-01-18] Guarded auth current-user dependency
  - Refactored `get_current_user` in `backend/app/auth/helpers.py` to use guard clauses.
  - Status: completed.

- [2026-01-18] Added JWT subject constant
  - Added `JWT_ID_FIELD` and used it for JWT subject read/write in auth helpers.
  - Status: completed.

- [2026-01-18] Wrapped auth helpers in UserAuthenticator
  - Converted helper functions into `UserAuthenticator` static methods and updated auth route usage.
  - Status: completed.

- [2026-01-18] Renamed auth helpers module
  - Renamed `backend/app/auth/helpers.py` to `backend/app/auth/user_authenticators.py` and updated imports.
  - Status: completed.

- [2026-01-18] Added auth login helper and error
  - Added `UserAuthenticator.authenticate_user_login` and `InvalidCredentialError`; updated login route to handle it.
  - Status: completed.

- [2026-01-18] Applied dependency inversion to auth helpers
  - Added hasher/token handler protocols and injected `Encrypter`/`JwtHandler` into `UserAuthenticator`.
  - Updated auth routes to use authenticator instances instead of static helpers.
  - Status: completed.

- [2026-01-18] Fixed JwtHandler method signatures
  - Added `self` parameters for instance methods so PyreFly accepts injected token handler usage.
  - Status: completed.

- [2026-01-18] Reverted auth helpers to static usage
  - Removed dependency injection/protocols and restored static method calls for `Encrypter`, `JwtHandler`, and `UserAuthenticator`.
  - Status: completed.

- [2026-01-18] Moved PyreFly to dev dependencies
  - Removed `pyrefly` from runtime deps and kept it in the dev dependency group; refreshed `backend/uv.lock`.
  - Status: completed.

- [2026-01-18] Simplified auth live DB URL lookup
  - Updated `backend/tests/integration/test_auth_live.py` to use settings for the database URL.
  - Status: completed.

- [2026-01-18] Reused filesystem helper in auth live test
  - Updated Alembic config setup in `backend/tests/integration/test_auth_live.py` to use `FileSystemUtils.backend_root()`.
  - Status: completed.

- [2026-01-18] Centralized Alembic config factory for tests
  - Added `backend/tests/conftest.py` fixture and updated migration/auth integration tests to use it.
  - Status: completed.

- [2026-01-18] Documented Alembic config factory fixture
  - Added a docstring explaining when to use `alembic_config_factory` in tests.
  - Status: completed.

- [2026-01-18] Clarified Alembic fixture rationale
  - Expanded the conftest docstring to explain avoiding accidental migrations on the wrong DB.
  - Status: completed.

- [2026-01-18] Added Alembic fixture usage example
  - Added a short example in the `alembic_config_factory` docstring.
  - Status: completed.

- [2026-01-18] Enforced Postgres URL in migration test
  - Added a guard to `backend/tests/integration/test_migrations_postgres.py` to fail fast if the DB URL is not Postgres.
  - Status: completed.

- [2026-01-18] Grouped Postgres migration helpers
  - Organized helper functions into `MigrationTestUtils` in `backend/tests/integration/test_migrations_postgres.py`.
  - Status: completed.

- [2026-01-18] Redacted DB URL debug output
  - Updated `/db/url` to return only the database driver name instead of full credentials.
  - Status: completed.

- [2026-01-18] Renamed DB URL response to driver field
  - `/db/url` now returns `database_driver` and the response model is `DatabaseDriverResponse`.
  - Updated auth unit/integration tests to assert the new field name.
  - Status: completed.

- [2026-01-18] Added explicit else branch in auth live cleanup
  - Added an `else` branch after the Postgres cleanup guard for clarity in `test_auth_live.py`.
  - Status: completed.

- [2026-01-18] Moved migration test to unit suite
  - Relocated `tests/integration/test_migrations.py` to `tests/unit/test_migrations.py` since it does not require Docker.
  - Status: completed.
