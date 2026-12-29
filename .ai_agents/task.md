# Task Log — .ai_agents/task.md

This file records tasks and progress. Update after any meaningful step.

Current project state
- The playable vertical slice is implemented: auth, lobbies, authoritative rooms,
  bots, projectile combat, round persistence, live standings, and score history.
- The production frontend is now Vite + React + strict TypeScript with a Canvas 2D
  renderer; the legacy JavaScript POC has been removed.
- The full Docker stack is validated and serves the game at `http://localhost:8080`.

Next actions
- Gather product feedback on the new interface and tune visual/gameplay details as
  requested; there is no required migration follow-up remaining.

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

Historical next actions (superseded)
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

- [2026-01-18] Clarified game server MVP scope
  - Noted that we will keep a simple single-room in-memory MVP while planning for future scalability.
  - Status: completed.

- [2026-01-18] Added game server MVP scaffold
  - Created game server core with FastAPI `/health` and `/ws`, single in-memory room, and tick/snapshot loops.
  - Added token validation helpers, protocol models, and a basic unit test.
  - Added `game_server/README.md` and `game_server/pyproject.toml` for local running.
  - Status: completed.

- [2026-01-18] Refactored game server architecture for SOLID layout
  - Moved `Player` and `GameRoom` into `game_objects/`, added per-connection receiver class.
  - Converted helpers to class-based providers/validators; removed standalone functions.
  - Updated protocol message parsing to classmethods and adjusted tests accordingly.
  - Status: completed.

- [2026-01-18] Added PyreFly + Poe tasks for game server
  - Added `pyrefly` dev dependency and `poethepoet` tasks (format, lint, type-check, unit-tests).
  - Added `game_server/pyrefly.toml` and updated `game_server/README.md` with new commands.
  - Status: completed.

- [2026-01-18] Switched game server routes to decorator style
  - Registered `/health` and `/ws` using FastAPI decorators while delegating logic to `GameServerRoutes`.
  - Status: completed.

- [2026-01-18] Inlined game server route logic
  - Moved `/health` and `/ws` handler logic directly into decorator functions in `game_server/app/main.py`.
  - Status: completed.

- [2026-01-18] Simplified game server settings usage
  - Removed the settings provider and pass `Settings` directly to the token validator and lifespan.
  - Updated token tests to use the settings model directly.
  - Status: completed.

- [2026-01-18] Renamed game server settings model
  - Renamed `Settings` to `GameServerSettings` and updated references in main, tokens, and tests.
  - Status: completed.

- [2026-01-18] Moved WS auth to query params
  - `/ws` now expects `token` and `run_id` query params so JWT validation happens before accepting the socket.
  - Status: completed.

- [2026-01-18] Reverted WS auth to HELLO payload
  - `/ws` accepts the connection, reads HELLO, and validates the token from the message instead of the URL.
  - Status: completed.

- [2026-01-18] Removed protocol from_payload helpers
  - Switched HELLO/INPUT parsing to direct `model_validate` calls and removed `from_payload` classmethods.
  - Status: completed.

- [2026-01-18] Added WS hello timeout setting
  - Added `hello_timeout_seconds` and applied it to the initial HELLO receive in `game_server/app/main.py`.
  - Status: completed.

- [2026-01-18] Renamed handshake payload variable
  - Renamed the initial HELLO payload variable to `client_handshake` in `game_server/app/main.py`.
  - Status: completed.

- [2026-01-18] Renamed HELLO message model
  - Renamed `HelloMessage` to `ClientHandshakeMessage` and updated imports/usages.
  - Status: completed.

- [2026-01-18] Renamed handshake timeout setting
  - Renamed `hello_timeout_seconds` to `client_handshake_timeout_seconds`.
  - Status: completed.

- [2026-01-18] Added learnings note on uvicorn reload
  - Documented server vs reloader process behavior in `learnings/uvicorn-reload-process.md`.
  - Status: completed.

- [2026-01-18] Expanded ASGI/FastAPI/Uvicorn learnings
  - Added fundamentals and operational notes for senior engineers to `learnings/uvicorn-reload-process.md`.
  - Status: completed.

- [2026-01-18] Added WSGI background section
  - Documented WSGI basics and contrasted it with ASGI in `learnings/uvicorn-reload-process.md`.
  - Status: completed.

- [2026-01-18] Added HTTP/WebSocket background section
  - Explained HTTP vs WebSocket behavior and how ASGI/Uvicorn handle them.
  - Status: completed.

- [2026-01-18] Added ASGI app invocation details
  - Documented how `app(scope, receive, send)` is called by Uvicorn and how receive/send are wired.
  - Status: completed.

- [2026-01-18] Added ASGI connection flow steps
  - Added a concise, stepwise connection flow description to `learnings/uvicorn-reload-process.md`.
  - Status: completed.

- [2026-01-18] Split PlayerEventReceiver into its own module
  - Moved `PlayerEventReceiver` out of `game_objects/room.py` into `app/receivers.py`.
  - Status: completed.

- [2026-01-18] Used TYPE_CHECKING for receiver type hints
  - Added TYPE_CHECKING import and removed the string annotation for `GameRoom` in `app/receivers.py`.
  - Status: completed.

- [2026-01-18] Moved input application into room loop
  - `PlayerEventReceiver` now only reads input; `GameRoom.run_receiver` applies inputs.
  - Updated websocket handler to call `room.run_receiver`.
  - Status: completed.

- [2026-01-18] Split GameRoom into composed services
  - Added `RoomState`, `RoomTicker`, `RoomSnapshotBroadcaster`, and `SpawnStrategy` to reduce room complexity.
  - `GameRoom` now composes these services and delegates responsibilities.
  - Status: completed.

- [2026-01-18] Return receiver from room registration
  - `GameRoom.register` now returns a `PlayerEventReceiver` and the websocket handler uses it directly.
  - Status: completed.

- [2026-01-18] Clarified websocket handler docstring
  - Updated the `/ws` handler docstring to note it runs the input receive loop.
  - Status: completed.

- [2026-01-18] Added receiver observable flow
  - `PlayerEventReceiver.run()` now publishes input events to subscribers.
  - `GameRoom` subscribes to receiver events during registration and the websocket handler only calls `receiver.run()`.
  - Status: completed.

- [2026-01-18] Switched receiver observable to reactivex
  - Replaced the custom input bus with a `reactivex` Subject in `app/receivers.py`.
  - Added `reactivex` to `game_server/pyproject.toml` dependencies.
  - Status: completed.

- [2026-01-18] Reverted receiver to custom input bus
  - Restored `InputEventBus` and removed the `reactivex` dependency from the game server.
  - Status: completed.

- [2026-01-18] Removed receiver subscriptions
  - Dropped the receiver subscribe/publish flow and moved input consumption back into `GameRoom.run_receiver`.
  - Status: completed.

- [2026-01-18] Moved receiver run handler to caller
  - `PlayerEventReceiver.run` now accepts a handler callable; websocket handler passes a room updater.
  - Status: completed.

- [2026-01-18] Injected receiver handler on construction
  - `GameRoom.register` now creates the receiver with an input handler; websocket just calls `receiver.run()`.
  - Status: completed.

- [2026-01-18] Added unit tests for game server classes
  - Added per-class unit tests under `game_server/tests/unit/` following module structure.
  - Covered Player, SpawnStrategy, RoomState, RoomTicker, RoomSnapshotBroadcaster, GameRoom, and PlayerEventReceiver.
  - Status: completed.

- [2026-01-18] Split room helpers into room/ package
  - Moved `SpawnStrategy`, `RoomState`, `RoomTicker`, and `RoomSnapshotBroadcaster` into `app/room/`.
  - Updated imports and relocated tests for room helpers into `tests/unit/room/`.
  - Status: completed.

- [2026-01-18] Fixed PyreFly issues in game_server tests
  - Introduced `WebSocketLike` protocol and updated room/receiver types to accept test doubles.
  - Adjusted test doubles to match the protocol and updated run-id reset assertions.
  - `RoomState.reset_if_empty` now returns a bool to aid test expectations.
  - Status: completed.

- [2026-01-18] Added acceleration-based movement with drag
  - Player input now sets acceleration, with velocity integration and air resistance in `Player.step`.
  - Added `air_resistance` setting and threaded it through `RoomTicker`/`GameRoom`/lifespan.
  - Updated unit tests for new acceleration/velocity behavior.
  - Status: completed.

- [2026-01-18] Replaced WebSocket protocol with AsyncMock specs
  - Removed `WebSocketLike` protocol and switched to `AsyncMock(spec=WebSocket)` in unit tests.
  - Updated room/receiver type hints to use the concrete `WebSocket` class.
  - Status: completed.

- [2026-01-18] Centralized WebSocket test fixture
  - Added `game_server/tests/conftest.py` with a shared `make_websocket` fixture.
  - Updated unit tests to use the fixture for AsyncMock WebSocket stubs.
  - Status: completed.

- [2026-01-18] Generalized WebSocket fixture side effects
  - Broadened `send_json_side_effect` typing to accept exceptions or callables in `tests/conftest.py`.
  - Status: completed.

- [2026-01-18] Simplified receiver test input
  - Removed the non-input placeholder message from `tests/unit/test_receivers.py`.
  - Status: completed.

- [2026-01-18] Restored WebSocket fixture factory style
  - Reverted `game_server/tests/conftest.py` to the factory-style `make_websocket` fixture and updated tests to use it.
  - Status: completed.

- [2026-01-18] Simplified WebSocket fixture inputs
  - Removed the positional `receive_messages` parameter and standardized on kw-only `receive_json_side_effect`/`send_json_side_effect`.
  - Updated receiver unit tests to use the kw-only side effect.
  - Status: completed.

- [2026-01-18] Tightened WebSocket side-effect typing
  - Added explicit `Exception | Callable | Iterable` typing for `receive_json_side_effect` and `send_json_side_effect` in the WebSocket test fixture.
  - Status: completed.

- [2026-01-18] Documented WebSocket test inputs
  - Added fixture docstring guidance for passing input messages via `receive_json_side_effect`.
  - Status: completed.

- [2026-01-18] Renamed WebSocket factory and typed call sites
  - Renamed the inner fixture helper to `build_websocket` and added explicit `WebSocket` annotations for websocket instances in tests.
  - Status: completed.

- [2026-01-18] Typed WebSocket fixture usage in tests
  - Added `WebsocketCallable` annotations for `make_websocket` fixture parameters and exposed `tests` as a package for importable typing.
  - Status: completed.

- [2026-01-18] Added game server container scaffold
  - Added `game_server/Dockerfile` and registered the `game_server` service in `docker-compose.yml`.
  - Status: completed.

- [2026-01-18] Added backend logging on WS connect
  - Added a game server backend client to call `GET /api/auth/me` with access tokens on websocket connect.
  - Logged the user in the backend `/api/auth/me` route and wired `BACKEND_BASE_URL` in compose.
  - Status: completed.

- [2026-01-18] Moved auth logging to game server
  - Removed backend-side `/api/auth/me` logging and log user details in the game server after fetching from the backend.
  - Status: completed.

- [2026-01-18] Logged player id in game server
  - Restored `BackendClient.log_user_from_token` and logged `player_id` in the websocket handler after token validation.
  - Status: completed.

- [2026-01-18] Added WS integration test
  - Added `game_server/tests/integration/test_ws_live.py` to register a user, connect to the game server, and assert snapshot broadcasts.
  - Added `websockets` dev dependency and registered `docker`/`integration` pytest markers.
  - Status: completed.

- [2026-01-18] Removed backend auth logging flow
  - Dropped backend client usage and access token from the game server handshake; removed user logging from the websocket handler.
  - Status: completed.

- [2026-01-18] Added /api/runs endpoint
  - Added backend `POST /api/runs` returning a fixed run id, ws_url, and game token.
  - Added unit test for runs response and updated the game server live test to fetch game tokens via this route.
  - Status: completed.

- [2026-01-18] Consolidated backend test client fixture
  - Moved shared async client/DB override fixture into `backend/tests/conftest.py` and removed per-file duplicates.
  - Status: completed.

- [2026-01-18] Moved backend constants into settings
  - Centralized JWT subject field and default run id in `backend_config` and updated auth/runs/tests to read from settings.
  - Status: completed.

- [2026-01-18] Synced CI for game server integration tests
  - Fixed game server CI cache key and install steps, added env vars, and added a Poe `integration-tests` task.
  - Status: completed.

- [2026-01-18] Consolidated integration CI jobs
  - Combined backend and game server integration tests into a single job to reuse Docker build/start.
  - Fixed lint cache keys to target the correct project pyproject files.
  - Status: completed.

- [2026-01-18] Refreshed documentation
  - Updated root README, backend/game_server READMEs, and docs/ to match current endpoints, tokens, and single-room behavior.
  - Status: completed.

- [2026-01-24] Simplified game server WebSocket test fixture usage
  - Updated `make_websocket` to return a default mock wrapper with helper methods and adjusted unit tests to use it.
  - Status: completed.

- [2026-01-24] Hardcoded JWT subject and default run id
  - Restored JWT subject to fixed `sub` claim in backend auth/token flows and tests.
  - Removed configurable `jwt_id_field`/`default_run_id` settings to align with game server expectations.
  - Status: completed.

- [2026-01-24] Reintroduced JWT subject/run id settings
  - Added `jwt_id_field` and `default_run_id` to backend and game server settings with matching defaults.
  - Updated backend auth/runs and game server token validation/tests to read the settings values.
  - Status: completed.

- [2026-01-24] Documented JWT subject claim usage
  - Added backend and game server README notes explaining `JWT_ID_FIELD` as the claim name for user ids in tokens.
  - Status: completed.

- [2026-01-24] Added static web client POC
  - Created `client/` HTML/CSS/JS for auth + run creation + WS connect + canvas rendering.
  - Served the client from the backend at `/client` and documented usage in docs/README.
  - Status: completed.

- [2026-01-24] Fixed client static mount in Docker
  - Added backend `/client` mount fallback and docker-compose volume for `client/` to avoid missing directory errors.
  - Status: completed.

- [2026-01-24] Refined client POC UI/UX
  - Added form semantics, status tones, connection pill, and stronger visual hierarchy in the static client.
  - Improved button states and status feedback in the client script.
  - Status: completed.

- [2026-01-24] Added client standards doc
  - Created `client/standards.md` with design and robustness standards plus a change certification checklist.
  - Status: completed.

- [2026-01-24] Added client tests (Playwright + Vitest)
  - Added `client/package.json` with Playwright and Vitest plus unit and E2E test configs.
  - Extracted input normalization to `client/lib/inputs.js` and added unit tests.
  - Added Playwright E2E test and documented usage in `docs/client.md`.
  - Status: completed.

- [2026-01-24] Generated client lockfile
  - Added `client/package-lock.json` via `npm install` to lock Playwright/Vitest deps.
  - Status: completed.

- [2026-01-24] Scoped Vitest to unit tests
  - Updated `client/vitest.config.js` to only include `tests/unit` so Playwright specs aren't collected.
  - Status: completed.

- [2026-01-24] Auto-install Playwright browsers
  - Added `postinstall` script for `npx playwright install` and documented in `docs/client.md`.
  - Updated client standards to mention Playwright browser installation.
  - Status: completed.

- [2026-01-24] Ignored client dependency artifacts
  - Added client `node_modules`, Playwright caches, and test reports to `.gitignore`.
  - Status: completed.

- [2026-01-24] Added websocket packet logging
  - Added client-side WS send/receive logging with token redaction.
  - Added game server debug logs for hello/input/snapshot and log-level env toggle.
  - Status: completed.

- [2026-01-24] Increased player acceleration
  - Raised default `player_speed` in game server settings to make movement more responsive.
  - Status: completed.

- [2026-01-24] Added WS disconnect control
  - Added a disconnect button and red offline status pill in the client UI.
  - Wired disconnect behavior in `client/app.js`.
  - Status: completed.

- [2026-01-24] Fixed reconnect/disconnect button states
  - Disabled reconnect while connected, enabled it only after disconnect, and tracked connection state in `client/app.js`.
  - Status: completed.

- [2026-01-24] Cleaned up client code structure
  - Consolidated element lookups, added config constants, and simplified state handling in `client/app.js`.
  - Status: completed.

- [2026-01-24] Documented client input intent flow
  - Updated README, docs, and understanding to note client handles key presses and sends normalized input intent; server validates/clamps.
  - Status: completed.

- [2026-01-24] Added nginx front door for client
  - Added `nginx/default.conf` to serve the static client and proxy `/api` + `/ws`.
  - Added nginx service to docker-compose and updated docs/readme defaults.
  - Status: completed.

- [2026-01-24] Wired nginx into CI and removed backend client mount
  - Added nginx startup + smoke checks in CI integration job.
  - Removed backend `/client` mount and client volume from compose; nginx now serves the UI.
  - Status: completed.

- [2026-01-24] Added client tests to CI integration
  - Install Node deps and Playwright browsers, then run unit + E2E tests once services are up.
  - Status: completed.

- [2026-01-24] Split client unit tests into separate CI job
  - Added `lint-and-unit-test-client` job and removed unit tests from integration job.
  - Status: completed.

- [2026-01-24] Added websocket error logging
  - Client logs WS open/close/error details; game server logs token failures and disconnect codes.
  - Status: completed.

- [2026-01-24] Returned WS path instead of full URL
  - Backend `/api/runs` now returns `ws_path`; client builds ws:// or wss:// from current host.
  - Updated integration tests, docs, and env vars to use `GAME_SERVER_WS_PATH`.
  - Status: completed.

- [2026-01-24] Fixed WS integration test default
  - Defaulted ws base URL to `ws://localhost:8001` when `GAME_SERVER_WS_URL` isn't set.
  - Status: completed.

- [2026-01-24] Send initial snapshot on connect
  - Game server now sends a snapshot immediately after WELCOME to avoid empty client state on first connect.
  - Status: completed.

- [2026-01-25] Refactored client app.js into modules
  - Wired `client/app.js` to shared lib modules (`config`, `dom`, `ui`, `api`, `ws`, `render`) for readability and separation of concerns.
  - Kept behavior consistent while simplifying websocket and render loops.
  - Status: completed.

- [2026-01-25] Documented JS POC motivation
  - Added rationale in `docs/client.md` for keeping the static JS POC before moving to Vite + TypeScript.
  - Status: completed.

- [2026-01-25] Added JSDoc comments to client functions
  - Documented functions in `client/app.js` and `client/lib/*` with concise JSDoc blocks.
  - Status: completed.

- [2026-01-25] Added client linting and protocol helpers
  - Added shared message type constants and JSDoc typedefs for client protocol shapes.
  - Added JSON parse error surfacing, connection reset helper, and ESLint config + script.
  - Added `client/README.md` with usage and scripts.
  - Status: completed.

- [2026-01-25] Added client lint to CI
  - Updated `.github/workflows/ci.yml` to run `npm run lint` in the client unit-test job.
  - Status: completed.

- [2026-01-25] Fixed client lint unused var
  - Renamed unused JSON parse error variable in `client/lib/api.js` to satisfy ESLint.
  - Status: completed.

- [2026-01-25] Resolved eslint unused catch binding
  - Updated `client/lib/api.js` to use a bindingless catch block for JSON parse failures.
  - Status: completed.

- [2026-01-25] Made Playwright base URL act-aware
  - Updated `client/playwright.config.js` to use `host.docker.internal` when `ACT=true` so local `act` runs can reach nginx.
  - Status: completed.

- [2026-01-25] Documented ACT base URL override
  - Added a note in `client/README.md` explaining `ACT=true` for Playwright base URL when using `act`.
  - Status: completed.

- [2026-01-25] Added Playwright base URL fallback
  - Updated `client/tests/e2e/client.spec.js` to try multiple base URLs when running under `act`.
  - Status: completed.

- [2026-01-27] Added IPv4 fallback for client e2e
  - Updated `client/tests/e2e/client.spec.js` to try 127.0.0.1 before localhost in non-act runs.
  - Status: completed.

- [2026-01-28] Fixed /client redirect to preserve port
  - Added `absolute_redirect off;` in `nginx/default.conf` so `/client` redirects to `/client/` without losing the port.
  - Status: completed.

- [2026-01-28] Added periodic game server state logging
  - Removed per-input and per-snapshot debug logs, replaced with interval-based state logging configurable via `state_log_interval_seconds`.
  - Threaded the log interval through `GameRoom`, `PlayerEventReceiver`, and `RoomSnapshotBroadcaster`.
  - Status: completed.

- [2026-02-03] Cleared pressed keys on focus loss
  - Added blur/visibilitychange handlers and reset input state when the websocket disconnects to prevent stuck movement.
  - Status: completed.

- [2026-02-03] Documented E2E base URL fallback
  - Added a short comment explaining why Playwright tries multiple base URLs under certain environments.
  - Status: completed.

- [2026-02-03] Added plan for rotating guns/projectiles
  - Documented the PR breakdown and considerations in docs/plan.md.
  - Status: completed.

- [2026-02-03] PR1 scaffold: gun/projectile schema + settings
  - Added projectile model, snapshot fields (gun_angle/score/projectiles), and game server settings defaults.
  - Updated unit tests for player snapshots, room snapshot payloads, and new settings/projectile coverage.
  - Status: completed (client lint/unit tests failed under Node 16 in this environment).

- [2026-02-03] Updated scoring spec for projectile hits
  - Documented hit penalty (target loses 1, floor at 0) in docs/plan.md and .ai_agents/understanding.md.
  - Status: completed.

- [2026-02-03] PR2: projectile sim, scoring, round reset (server)
  - Added projectile step/out-of-bounds, gun rotation + firing cooldown, hit detection with score updates, and round reset behavior in the game server tick loop.
  - Updated settings to include player radius and expanded unit tests for ticker, projectiles, and state resets.
  - Status: completed.

- [2026-02-03] Updated projectile bounds for rectangular arenas
  - Refactored projectile bounds checks to accept width/height and adjusted usages/tests.
  - Status: completed.

- [2026-02-03] Refactored RoomTicker for clarity
  - Split tick logic into focused helpers for time advance, player updates, projectile flow, and round resets.
  - Status: completed.

- [2026-02-03] Refactored room simulation into systems
  - Added arena/clock/config helpers, split player/projectile/round/score systems, and updated state/spawn/player boundaries.
  - Updated unit tests for new interfaces and validated game_server.
  - Status: completed.

- [2026-02-03] Refactored GameRoom init to accept config objects
  - GameRoom now accepts arena/movement/combat/round config instances; updated main and unit tests.
  - Status: completed.

- [2026-02-03] Removed string type hint in Player.step
  - Imported Arena directly to avoid quoted type hints and keep dependencies explicit.
  - Status: completed.

- [2026-02-03] Renamed config params for clarity
  - Updated system constructors and tests to use movement_config/combat_config naming.
  - Status: completed.

- [2026-02-03] Grouped game server settings into nested configs
  - Added arena/movement/combat/round submodels and updated main/test defaults to use them.
  - Status: completed.

- [2026-02-03] Added fire input gating for projectiles
  - Input now includes fire flag; server only spawns projectiles when fire is pressed and cooldown elapsed.
  - Updated player input handling, tests, and protocol docs.
  - Status: completed.

- [2026-02-03] Passed InputMessage through input handlers
  - Player.apply_input and GameRoom.update_input now accept InputMessage directly; updated tests.
- [2026-02-03] Added fire input to client payload
  - Client now sends fire flag (spacebar) and docs updated to reflect INPUT fire field.
  - Status: completed.
- [2026-02-11] Render guns/projectiles in client UI
  - Added gun/projectile rendering in `client/lib/render.js` with new config defaults.
  - Added a unit test to cover rendering with players/projectiles.
  - Status: completed.
- [2026-02-11] Hardened render fallback for missing players list
  - Render now draws `snapshot.you` when `players` is missing/empty so guns/projectiles still appear.
  - Status: completed.
- [2026-02-11] Increased gun/projectile visibility defaults
  - Added safe defaults in the renderer for gun/projectile sizes/colors so visuals render even if config is stale.
  - Status: completed.
- [2026-02-11] Slowed gun rotation and projectile speed defaults
  - Reduced default gun rotation speed and projectile speed in `game_server/app/settings.py`.
  - Updated settings unit test expectations accordingly.
  - Status: completed.
- [2026-02-11] Spawn projectiles from gun tip
  - Added `gun_barrel_length` to combat config and used it in projectile spawn position calculations.
  - Added room ticker unit coverage for muzzle-origin projectile spawning and validated game server unit tests.
  - Status: completed.
- [2026-02-11] Align client render sizes to world units
  - Switched player/gun/projectile sizing in client render to world-unit scaling so muzzle-origin projectiles visually match server physics.
  - Updated render unit test config to match the new keys.
  - Status: completed.
- [2026-02-11] Spawn-tick projectile movement ordering fix
  - Updated projectile simulation ordering so existing projectiles move before spawning new ones; newly spawned projectiles now remain at muzzle position for their spawn tick.
  - Added unit coverage to assert no movement on the spawn tick.
  - Status: completed.
- [2026-02-11] Tuned combat defaults for larger gun/player and faster projectiles
  - Updated game server combat defaults: `player_radius=20`, `gun_barrel_length=40`, `projectile_speed=500`.
  - Updated client visual world-size defaults to keep rendered player/gun in sync with server config.
  - Status: completed.
- [2026-02-12] Synced client render sizes from server welcome payload
  - Extended `WELCOME` protocol with combat sizing payload (`player_radius`, `gun_barrel_length`, `projectile_radius`).
  - Updated client to consume handshake combat sizing and use runtime render config instead of static-only sizing.
  - Updated tests and expectations to match current tuned combat defaults.
  - Status: completed.
- [2026-02-12] Added snapshot-window freeze for new projectiles
  - New projectiles now hold at muzzle for a computed freeze window derived from `tick_hz/snapshot_hz`, reducing first-visible-frame drift from the gun tip.
  - Added unit test coverage for freeze-window behavior in room ticker tests.
  - Status: completed.
- [2026-02-12] Refreshed combat sizing on every snapshot and tuned movement speed
  - Added optional combat sizing payload to snapshots and applied it in the client on each snapshot to prevent render drift from server physics.
  - Increased default movement acceleration (`player_speed`) to 4000.0 for improved feel with larger player radius.
  - Status: completed.
- [2026-02-12] Fixed multiplayer input loss on reconnection/same-player sessions
  - Game room now enforces active websocket ownership per `player_id` by replacing and closing prior sockets for that player.
  - Unregister now validates websocket ownership so stale disconnects cannot remove active players, and player input state resets on session replacement.
  - Added unit tests for connection replacement and stale-unregister protection.
  - Status: completed.
- [2026-02-12] Added runtime settings env file for game_server
  - Added `load_settings()` with `GAME_SERVER_ENV_FILE` override and wired main app startup to use it.
  - Updated compose to mount `game_server/game_server.env` into container so tuning no longer requires image rebuild.
  - Added unit coverage for env-file loading behavior and updated README usage notes.
  - Status: completed.
- [2026-02-12] Disabled partial nested settings overrides
  - Removed partial nested model merging from game server settings, requiring complete nested sections in env overrides.
  - Expanded settings tests to assert full nested override success and partial nested override validation failure.
  - Updated `game_server/game_server.env` to include full explicit parameter set.
  - Status: completed.
- [2026-02-12] Refactored combat payload construction
  - Extracted shared `combat_payload_from_config` helper and replaced duplicated payload mapping in websocket welcome, initial snapshot, and periodic snapshot paths.
  - Simplified snapshot broadcaster by caching payload at initialization and added unit coverage for helper mapping.
  - Status: completed.
- [2026-02-12] Fixed stale-snapshot reconnect eviction race
  - Updated snapshot broadcast cleanup to remove a player only when the failed websocket is still the active connection for that `player_id`.
  - Added unit coverage to ensure stale send failures from replaced sockets do not evict the active session.
  - Status: completed.
- [2026-02-12] Expanded unit coverage for newly added helper paths
  - Extracted client combat render-config helpers into `client/lib/combatRenderConfig.js` and added dedicated unit tests.
  - Added server unit tests for projectile spawn freeze behavior, ticker freeze-window helper, and combat payload inclusion in room snapshot builders.
  - Status: completed.
- [2026-02-12] Made combat payload required in WS messages
  - Updated protocol models so `WELCOME` and `SNAPSHOT` both require `combat` sizing payload.
  - Tightened `RoomSnapshotBroadcaster` constructor to require `CombatConfig` and updated unit tests accordingly.
  - Status: completed.
- [2026-02-12] Clarified projectile freeze-window helper intent
  - Added a docstring to `_projectile_spawn_freeze_ticks` explaining that freeze ticks cover about one snapshot window so clients render muzzle-origin projectiles before movement advances.
  - Status: completed.
- [2026-02-12] Fixed Pyrefly mock assertion typing in game room tests
  - Replaced direct `websocket.close.assert_awaited_once()` access with `cast(AsyncMock, websocket.close).assert_awaited_once()` in `test_game_room.py`.
  - Adjusted boolean assertion style to avoid an unnecessary-comparison warning.
  - Status: completed.
- [2026-02-12] Removed cast from websocket close assertion in tests
  - Replaced cast-based assertion with a helper that narrows `websocket.close` via `isinstance(..., AsyncMock)` before asserting awaited-once.
  - Re-validated with Pyrefly and targeted pytest suite.
  - Status: completed.
- [2026-02-12] Inlined websocket close assertion in game room test
  - Removed the one-off helper and inlined the AsyncMock narrowing/assertion at the call site for readability.
  - Re-validated with Pyrefly and targeted pytest suite.
  - Status: completed.
- [2026-02-12] Started projectile score persistence + leaderboard feature set
  - Added `plan.md` with comprehensive implementation plan and step-level checklist for projectile bounce/lifetime/self-hit scoring, minute-round persistence, history API, and UI leaderboard updates.
  - Status: in-progress (executing Step 2 backend persistence/API first).
- [2026-02-12] Implemented projectile penalties, round score persistence, and score UI/history
  - Backend:
    - Added `PlayerScore` ORM model and Alembic migration `4d8f1a2b9c3d` creating `player_scores`.
    - Added `POST /api/scores/round` (service-secret protected) to ingest round-end score batches.
    - Added `GET /api/scores/history` (auth) so players can fetch prior saved scores.
    - Added unit tests for score routes and expanded migration tests for `player_scores`.
  - Game server:
    - Added projectile lifetime config (`combat.projectile_lifetime_seconds`, default 5s).
    - Updated projectile simulation to bounce off arena walls instead of despawning at bounds.
    - Enabled self-hit collisions and changed hit scoring to target-only penalty (`score -= 1`).
    - Added asynchronous round score reporting to backend at minute resets via `BackendRoundScoreReporter`.
    - Updated ticker/round systems and expanded unit tests for bounce/lifetime/self-hit/reporting.
  - Client:
    - Added live leaderboard rendering for top 5 players plus current player.
    - Added previous score history panel with authenticated fetch button.
    - Added leaderboard unit tests.
  - Ops/config:
    - Added `SERVICE_SECRET` to backend compose environment and backend/game-server settings support.
  - Validation completed:
    - backend: `ruff check`, `pyrefly check`, `pytest tests/unit`
    - game_server: `ruff check`, `pyrefly check`, `pytest tests/unit`
    - client: `npm run lint`, `npm run test:unit`
  - Status: completed.
- [2026-02-13] Fixed runtime regressions: missing player_scores table, key-scroll, reset messaging
  - Backend Docker image now includes Alembic files and runs `alembic upgrade head` before starting Uvicorn to prevent `UndefinedTableError` for `player_scores` on fresh deploys.
  - Game server snapshots now include `round` number; round increments on reset.
  - Client now prevents default page scrolling for gameplay keys (`Space`, arrows, numpad directions) outside text inputs.
  - Client now displays a status message when a new round begins (`scores saved` reset notice).
  - Validation: client lint/unit and game_server ruff/pyrefly/unit all passing.
  - Status: completed.
- [2026-02-13] Made HUD time server-authoritative in seconds
  - Added `elapsed_seconds` and `round_elapsed_seconds` to snapshot payloads.
  - Client timer now uses `round_elapsed_seconds` (fallback to tick/tick_hz) and formats as `mm:ss`.
  - Validation: game_server unit suite + client lint/unit all passing.
  - Status: completed.
- [2026-02-13] Improved client snapshot debug output and forced script cache-bust
  - Snapshot WS logs now include `round`, `elapsed_seconds`, and `round_elapsed_seconds` in addition to `tick`.
  - `client/index.html` now loads `app.js` with a version query string to avoid stale browser module cache during rapid iteration.
  - Validation: client lint/unit tests passing.
  - Status: completed.
- [2026-02-13] Fixed history list causing responsive layout expansion
  - Constrained scoreboard/history card/grid min widths (`min-width: 0`) so long content cannot grow the sidebar track.
  - Added history list overflow handling and run-id wrapping (`overflow-wrap:anywhere`) to prevent horizontal expansion when loading many/long score entries.
  - Validation: client lint and unit tests passing.
  - Status: completed.
- [2026-02-13] Fixed arena canvas distortion on score-history load
  - Added `ResizeObserver` in client app to resize canvas when layout changes, not only on window resize.
  - Updated grid layout with `align-items: start` to avoid sidebar height stretching the arena container.
  - Added `scrollbar-gutter: stable` to prevent breakpoint/layout shifts when page scrollbar appears.
  - Validation: client lint and unit tests passing.
  - Status: completed.
- [2026-02-13] Stabilized sidebar/history layout and limited previous-score list
  - Client history requests now ask backend for only top 5 entries (`limit=5`).
  - UI hard-caps rendered history entries to 5 as a guard.
  - History list now uses fixed height + contained scroll; run IDs are truncated with ellipsis to prevent width/height expansion.
  - Canvas resize is forced after history render to keep arena dimensions in sync if layout shifts.
  - Validation: client lint and unit tests passing.
  - Status: completed.
- [2026-02-13] Further stabilized arena/sidebar layout under top-5 history interactions
  - Desktop grid now uses fixed sidebar width (`360px`) with second track `minmax(0,1fr)` to avoid subtle width reallocation.
  - Sidebar panel width pinned to match grid track; mobile keeps full width.
  - Arena now uses fixed height (`520px` desktop, `420px` mobile) to prevent min-height growth/reflow side effects.
  - History list now always reserves scrollbar gutter and uses always-on vertical scroll to avoid width shifts when rows appear.
  - Renamed score history UI text to "Top 5 Scores" and button to "Load Top 5 Scores".
  - Validation: client lint and unit tests passing.
  - Status: completed.
- [2026-02-13] Locked desktop layout and switched score history to all-time top scores
  - Backend `/api/scores/history` now orders by `score DESC, recorded_at DESC` so results are best all-time scores (not most recent first).
  - Added backend unit test verifying all-time top-score ordering.
  - Client desktop layout now uses fixed-height app with internal sidebar scrolling to avoid arena reflow when loading scores.
  - Validation: backend ruff/pyrefly + score unit tests and client lint/unit tests all passing.
  - Status: completed.
- [2026-02-13] Refactored client input/time helpers for maintainability
  - Extracted timer logic into `client/lib/time.js` (`formatElapsedTime`, `resolveSnapshotElapsedSeconds`) and updated app flow to use it.
  - Extracted keyboard scroll-prevention decision logic into `client/lib/keyboard.js` (`shouldPreventGameplayScroll`).
  - Removed duplicate local GET request helper in `client/app.js`; now reuses `getJson` from `client/lib/api.js`.
  - Standardized score-history status strings to "top scores" wording.
  - Added unit tests: `client/tests/unit/time.test.js` and `client/tests/unit/keyboard.test.js`.
  - Validation: `npm run lint` and `npm run test:unit` passing (23 tests).
  - Status: completed.
- [2026-02-13] Added missing docstrings in room simulation modules
  - Added concise docstrings to previously undocumented constructors/private helpers in `round_system.py`, `snapshots.py`, `state.py`, and `ticker.py`.
  - Verified with game_server `ruff`, `pyrefly`, and targeted unit tests for room ticker/snapshots/state.
  - Status: completed.
- [2026-02-13] Refactored round score reporter to explicit abstract interface + no-op implementation
  - `RoundScoreReporter` is now an abstract base class with abstract `submit`/`close` methods.
  - Added `NoOpRoundScoreReporter` for explicit default behavior when persistence is disabled/unset.
  - Updated `RoomTicker` default wiring to use `NoOpRoundScoreReporter` instead of instantiating the base class.
  - Added unit test for no-op reporter semantics and revalidated ticker/reporter tests.
  - Validation: game_server ruff/pyrefly + targeted unit tests passing.
  - Status: completed.

- [2026-02-15] Added multi-lobby support and round lifecycle phases across backend/game_server/client
  - Backend:
    - Added static lobby catalog in `runs` route and new `GET /api/runs/lobbies`.
    - Extended `POST /api/runs` to accept `lobby_id` and return `lobby_id` + `max_players` with token scoped to that lobby/run id.
    - Added/updated unit tests in `backend/tests/unit/test_runs.py` for default lobby, selected lobby, unknown lobby rejection, and lobby listing.
  - Game server:
    - Boot now creates three `GameRoom` instances (`lobby-1/2/3`) and routes websocket sessions by run/lobby id.
    - Added per-room capacity enforcement (`RoomFullError`) and unit coverage.
    - Implemented explicit round lifecycle (`waiting`, `active`, `round_end`, `countdown`) so rounds only run with at least one player.
    - Added round-end top-5 standings state and snapshot protocol fields; added 10-second countdown phase before next round reset/start.
    - Updated round/ticker/state/snapshot systems and expanded unit tests for transitions and metadata.
  - Client:
    - Added lobby selector UI populated from `/api/runs/lobbies`.
    - Run creation now submits selected `lobby_id`.
    - Added round overlay UI for round-end acknowledgment (top 5) and next-round countdown.
    - Added unit test coverage for overlay phase rendering helper (`client/tests/unit/round-phase.test.js`).
  - Validation run:
    - backend: `ruff check`, `pyrefly check`, `pytest tests/unit` all passing.
    - game_server: `ruff check`, `pyrefly check`, `pytest tests/unit` all passing.
    - client: lint/unit execution blocked in this environment due Node 16 runtime (`structuredClone` / `crypto.getRandomValues` missing for current eslint/vite/vitest stack).
  - Status: completed.
- [2026-02-15] Fixed lobby selector usability and moved lobby info out of arena HUD
  - Client now falls back to local lobby defaults when `/api/runs/lobbies` is unavailable, so lobby selection remains usable instead of disabled.
  - Lobby dropdown is no longer force-disabled after websocket connect.
  - Added dedicated arena header above canvas showing active lobby and player count; removed lobby/player context from in-canvas HUD.
  - Validation: client `npm run lint` and `npm run test:unit` passing under Node 20.
  - Status: completed.
- [2026-02-15] Moved arena time into top metadata header and gated lobby metadata behind auth
  - Client arena header now shows Lobby, Players, and Time together above the canvas.
  - Removed in-canvas HUD time panel.
  - Arena metadata header is hidden until authentication succeeds.
  - Validation: `npm run lint` and `npm run test:unit` passed under Node 20.
  - Status: completed.
- [2026-02-15] Removed remaining top-of-arena metadata header and moved values into Match card
  - Deleted the `arenaHeader` bar from the arena pane so no metadata header remains in the upper arena area.
  - Reused metadata fields (Lobby/Players/Time) inside the Match card under run info, still hidden until auth.
  - Validation: client `npm run lint` and `npm run test:unit` passed under Node 20.
  - Status: completed.
- [2026-02-15] Restored arena metadata header above canvas and removed duplicate placement confusion
  - Moved `arenaHeader` (Lobby/Players/Time) back to the arena pane above the canvas.
  - Removed alternate metadata placement from the Match card.
  - Kept auth gating unchanged (`arenaHeader` remains hidden until auth success).
  - Bumped client script cache-bust to `app.js?v=20260215-4`.
  - Validation: `npm run lint` and `npm run test:unit` passed under Node 20.
  - Status: completed.
- [2026-02-15] Fixed persistent empty in-arena top bar by enforcing hidden-attribute CSS behavior
  - Added `.round-overlay[hidden]{display:none;}` so hidden round overlay does not render as an empty header-like bar in the arena.
  - Added `.arena-header[hidden]{display:none;}` for consistent hidden behavior on metadata header.
  - Added stylesheet cache-bust query in `client/index.html` to ensure CSS fix is picked up promptly.
  - Validation: client `npm run lint` and `npm run test:unit` passed under Node 20.
  - Status: completed.
- [2026-02-15] Refactored duplicate round-standings serialization logic
  - Centralized standings-to-snapshot conversion in `game_server/app/room/round_standings.py` via `serialize_round_standings`.
  - Updated `GameRoom` and `RoomSnapshotBroadcaster` to use shared serializer, removing duplicate private helpers.
  - Validation: backend/game_server/client lint+type+unit suites passing.
  - Status: completed.
- [2026-02-15] Implemented AI bot players with per-lobby count/difficulty tuning
  - Added `Player.is_bot` and new room `BotSystem` that spawns/prunes bots and drives nearest-target line-of-sight shooting behavior.
  - Added per-lobby bot configuration via `LOBBY_BOT_COUNTS` and `LOBBY_BOT_DIFFICULTIES` in game-server settings/env.
  - Wired main room construction to pass per-lobby bot count/difficulty into `GameRoom`/`RoomTicker`.
  - Updated round lifecycle to require at least one human (not bots) before starting/resuming rounds.
  - Excluded bots from round score persistence payloads and added full unit coverage for bot sync/controls, round gating, and bot-eviction-on-full-lobby behavior.
  - Validation: backend/game_server/client lint+type+unit suites all passing.
  - Status: completed.
- [2026-02-15] Aligned bot aiming with player-style rotation constraints
  - Bot aiming now rotates toward desired angle with per-tick angular cap (`gun_rotation_speed_rad_per_sec * dt`) instead of snapping instantly.
  - Added unit coverage to assert rotation-rate limiting and delayed firing when misaligned.
  - Validation: game_server (61), backend (19), client (26) unit tests all passing.
  - Status: completed.
- [2026-02-15] Finalized hit scoring rule and aligned tests/docs
  - Confirmed projectile hit scoring awards the shooter `+1` while applying `-1` to the hit player.
  - Kept self-hit behavior penalty-only (`-1`) with no shooter bonus.
  - Updated room ticker unit assertion and synchronized `.ai_agents/understanding.md` scoring notes to remove outdated target-only wording.
  - Validation: `uv run pytest tests/unit/room/test_score_system.py tests/unit/room/test_room_ticker.py` passing.
  - Status: completed.
- [2026-02-17] Refactored bot/lobby game-server code for readability and maintainability
  - Extracted `GameRoom.register` lock-path helpers (`_validate_or_initialize_run_locked`, `_ensure_human_player_registered_locked`, `_spawn_human_player_locked`) to make join/reconnect flow easier to reason about.
  - Simplified `RoundSystem` phase stepping and active-round completion checks with clearer helper boundaries.
  - Refactored `BotSystem` internals with shared idle-action helper and named behavior constants for deterministic aim-noise/strafe frequencies.
  - Refactored `GameServerLifespan` room construction into `_build_room` and normalized one websocket timeout log call to structured logging args.
  - Removed unnecessary `cast(...)` usage in bot/ticker tests by tightening helper parameter types to `BotDifficulty`.
  - Validation: `uv run ruff check`, `uv run pyrefly check`, and `uv run pytest tests/unit` all passing in `game_server/`.
  - Status: completed.
- [2026-02-17] Enforced player-equivalent bot gun rotation constraints
  - Updated `BotSystem` so bot guns rotate exactly like human players: constant forward rotation at `gun_rotation_speed_rad_per_sec`.
  - Removed bot target-snap gun turning and retained fire gating on alignment tolerance + cooldown.
  - Updated bot unit tests to assert forward constant-speed rotation behavior.
  - Validation: `uv run ruff check`, `uv run pyrefly check`, `uv run pytest tests/unit/room/test_bot_system.py tests/unit/room/test_room_ticker.py`.
  - Status: completed.
- [2026-06-01] Fixed game-server Docker runtime dependency split for RL branch
  - Moved `demo-rl-1` from base game-server runtime dependencies into the `training` dependency group so Docker app builds do not need the Git-based training package.
  - Aligned `game_server/Dockerfile` with the package's Python 3.12 requirement.
  - Trigger: `docker compose up --build` failed because the game-server runtime image attempted to install the Git dependency without `git` available.
  - Rebuilt the Docker stack successfully and connected `game_server/models/arenafighter-v0_best.pt` to `lobby-1` through `training.visualize`.
  - Note: the checkpoint expects a 63-feature observation shape, so visualization must use `--max-opponents 1`.
  - Status: completed.
- [2026-06-01] Added RL anti-corner-camping reward shaping
  - Updated training reward semantics so getting hit is `-1.0` instead of `-0.5`, matching the game score delta.
  - Added configurable corner penalty shaping to discourage corner camping during RL training without changing production scoring.
  - Added unit and env integration tests for score reward, corner penalty shape, and no-score corner/center behavior.
  - Validation: game_server targeted training tests, `ruff check`, `pyrefly check`, and full unit suite all passing.
  - Retrained `game_server/models/arenafighter-v0_best.pt` from the previous checkpoint for one ~2000-tick episode (`--max-opponents 1`, `--round-length-seconds 33.3333333333`).
  - Training result: episode reward `-14.0`, final deterministic eval `-8.2 ± 0.0`.
  - Restarted `training.visualize` so `lobby-1` is connected with the updated checkpoint.
  - Status: completed.
- [2026-06-02] Increased RL boundary-camping penalty and prepared scratch retraining
  - Replaced corner-only reward shaping with side/corner boundary shaping.
  - New training defaults: `boundary_penalty_scale=0.2`, `boundary_zone_fraction=0.15`.
  - Penalty now interpolates linearly from `-0.2` at an arena side/corner to `0.0` at 15% of the arena size from the boundary.
  - Validation: game_server targeted reward/env tests, `ruff check`, `pyrefly check`, and full unit suite all passing.
  - Retrained `game_server/models/arenafighter-v0_best.pt` from scratch for 2000 episodes (`--max-opponents 1`).
  - Training result: final average reward `-16.289`, final deterministic eval `-254.0 ± 0.0`, solved `False`.
  - Restarted `training.visualize` so `lobby-1` is connected with the scratch-trained checkpoint.
  - Status: completed.
- [2026-06-02] Increased RL hit penalty and continued training
  - Updated training reward semantics so getting hit is `-2.0`, increasing the penalty for failing to dodge bullets.
  - Validation: game_server targeted reward/env tests, `ruff check`, `pyrefly check`, and full unit suite all passing.
  - Continued training `game_server/models/arenafighter-v0_best.pt` from the previous checkpoint for 350 episodes (`--max-opponents 1`).
  - Training result: final average reward `-10.737`, final deterministic eval `-204.7 ± 0.0`, solved `False`.
  - Restarted `training.visualize` so `lobby-1` is connected with the updated checkpoint.
  - Status: completed.
- [2026-06-02] Added checkpoint-opponent self-play training and continued 300 episodes
  - Added `training.train --opponent-model` to load a frozen RL checkpoint as the training opponent instead of heuristic bots.
  - Added unit coverage proving `ArenaEnv` wires checkpoint opponents through `RLBotStrategy`.
  - Validation: targeted training tests, `ruff check`, `pyrefly check`, and full game_server unit suite all passing.
  - Continued training `game_server/models/arenafighter-v0_best.pt` for 300 episodes with both learner and opponent initialized from the current checkpoint (`--init-model` and `--opponent-model` set to the same file).
  - Training result: final average reward `-15.130`, final deterministic eval `-64.3 ± 17.9`, solved `False`.
  - Restarted `training.visualize` so `lobby-1` is connected with the self-play-trained checkpoint.
  - Status: completed.
- [2026-06-02] Added projectile velocities to live snapshots and regenerated checkpoint
  - Added `vx` and `vy` to projectile snapshots so live RL visualization receives projectile velocity features matching headless training observations.
  - Updated `training.snapshot_adapter` to read projectile velocity, with backward-compatible zero defaults if velocity is absent.
  - Updated client type docs for projectile velocity fields; rendering remains unchanged.
  - Validation: game_server targeted snapshot/adapter/env tests, `ruff check`, `pyrefly check`, and full unit suite all passing.
  - Client lint is blocked under local Node `v16.17.0` because ESLint 9 requires `structuredClone`; needs Node 20+ for validation.
  - Regenerated `game_server/models/arenafighter-v0_best.pt` with 300 additional self-play episodes using the current checkpoint for both learner init and frozen opponent.
  - Training result: final average reward `-17.278`, final deterministic eval `-88.6 ± 21.3`, solved `False`.
  - Rebuilt/restarted the Docker game_server/nginx stack and reconnected `training.visualize` to `lobby-1`.
  - Status: completed.
- [2026-06-09] Fed projectile snapshots to RL self-play opponents
  - Added projectile snapshots with `x`, `y`, `vx`, and `vy` to `BotWorldView`.
  - Updated `BotSystem` to include current room projectiles when calling bot strategies.
  - Updated `RLBotStrategy` so frozen checkpoint opponents consume projectile features instead of zero-padding them.
  - Validation: `python -m pytest tests/unit/room/test_bot_system.py tests/unit/training/test_rl_strategy.py`, targeted `ruff check`, and `pyrefly check` passing in `game_server/`.
  - Status: completed.
- [2026-06-09] Cleaned RL branch docs and commit artifacts
  - Added projectile-aware self-play and live-visualization sequence diagrams to `game_server/plans/rl-training-pipeline.md`.
  - Updated stale RL reward and snapshot-adapter wording to match current `vx`/`vy`, hit penalty, and boundary-shaping behavior.
  - Added `game_server/models/` to `.gitignore` so local checkpoints are not accidentally committed.
  - Restored generated `arena_game_server.egg-info` metadata so it is not included in the branch diff.
  - Validation: `game_server/.venv/bin/ruff check`, `game_server/.venv/bin/pyrefly check`, and `game_server/.venv/bin/python -m pytest tests/unit` all passing.
  - Status: completed.
- [2026-06-09] Fixed game-server CI Python requirement mismatch
  - CI failed in `lint-and-unit-test-game-server` during `uv lock --check` because `requires-python ==3.12` rejected CI's Python 3.12.3 interpreter.
  - Relaxed `game_server/pyproject.toml` to `requires-python = ">=3.12,<3.13"` and regenerated `game_server/uv.lock`.
  - Kept CI on public dev dependencies, added public training test dependencies (`gymnasium`, `numpy`) to the dev group, and made the private `demo-rl-1`/`rl_sandbox` checkpoint-load smoke test optional.
  - Validation: CI-equivalent `uv lock --check && uv sync --frozen && uv run poe lint && uv run poe type-check && uv run poe unit-tests` passed locally (`132 passed, 1 skipped`).
  - Status: completed.
- [2026-06-09] Fixed docs integration health failure
  - Integration CI failed waiting for docs health because MkDocs crashed rendering `modules/game-server/testing.md` with Pygments 2.20.0 and `pymdown-extensions==10.12`.
  - Pinned `Pygments<2.20` in `mkdocs/requirements.txt`.
  - Validation: docs container `mkdocs build --config-file=mkdocs.yml --strict` passed after the pin.
  - Status: completed.
- [2026-06-09] Corrected client projectile velocity type docs
  - Moved `vx`/`vy` JSDoc fields from `SnapshotPlayer` to `SnapshotProjectile` in `client/lib/types.js`.
  - Status: completed.
- [2026-08-03] Started complete Vite + React + TypeScript frontend replacement
  - Replaced the static JavaScript POC with a single Vite + React + strict
    TypeScript application; removed the old entry point, modules, styles, configs,
    and JavaScript tests.
  - Built a new responsive welcome/auth experience, arena-card lobby terminal,
    personal score archive, immersive match HUD, live leaderboard, round overlays,
    connection recovery, fullscreen action, and desktop/mobile layouts.
  - Added typed REST/WS contracts with Zod runtime validation, memory-only auth,
    a stale-socket-safe `GameSession`, 30 Hz input lifecycle, an external immutable
    `GameStore`, and a high-DPI Canvas renderer with authoritative sizing,
    interpolation, gun/player treatments, and velocity-based projectile trails.
  - Added ESLint/strict TypeScript, Vitest + Testing Library coverage, Playwright
    real-stack coverage, Vite dev proxies, and a pinned Node 20.20 runtime.
  - Production now uses a multi-stage Nginx image that compiles Vite and ships only
    `dist`; HTML is non-cached, hashed assets are immutable-cached, and `/client/`
    remains an SPA compatibility path. Compose now declares the docs upstream as an
    Nginx dependency after full-stack validation exposed the missing dependency.
  - Updated CI, root/client/module docs, MkDocs architecture/ADR/operations pages,
    `.ai_agents/understanding.md`, ignore rules, and client standards.
  - Validation: client lint, strict typecheck, 16 unit/component tests, production
    build, Docker frontend/docs/service builds, strict MkDocs build, Nginx config,
    backend-through-Nginx health, immutable cache headers, and Playwright
    registration → lobby → live WebSocket arena all pass.
  - Visual review: welcome, lobby, and live match inspected at desktop and phone
    viewports with no browser console errors.
  - Status: completed on branch `feat/vite-react-frontend`.

- [2026-08-04] Added procedural arena soundtrack
  - Added an opt-in 74 BPM Web Audio score generated entirely in the browser, with
    filtered pads, bass, arpeggios, percussion, and ambient noise but no external
    or copyrighted media asset.
  - Added one app-owned audio lifecycle and an accessible control shared across the
    welcome, lobby, and match headers. Playback survives screen transitions,
    suspends while the tab is hidden, fades on stop, and releases its AudioContext
    on stop or unmount.
  - Added focused lifecycle/control tests and extended the real-stack Playwright
    flow to enable the soundtrack and confirm that it remains active in the lobby.
  - Updated client architecture, service, standards, feature, and workflow docs.
  - Validation: ESLint, strict TypeScript, 18 Vitest tests, production Vite build,
    real-stack Playwright, and strict MkDocs all pass. Desktop welcome/lobby and
    390 px match layouts were visually inspected with no console errors or
    horizontal overflow.
  - Status: completed on branch `feat/vite-react-frontend`.

- [2026-08-04] Reworked soundtrack into an adaptive neon-arena composition
  - Replaced the slow four-chord loop with an original 92 BPM, eight-bar arrangement
    on a correct sixteenth-note grid: evolving chord voicings, warm patterned bass,
    arpeggios, recurring lead phrases, kick/snare/hats, textures, and transitions.
  - Added generated stereo convolution reverb, dotted delay, tone shaping, and
    compression without adding an audio download or licensing dependency.
  - Split the score into ambient, rhythm, and lead buses. The app now crossfades
    from a spacious welcome mix through the lobby pulse to the full match mix while
    preserving one uninterrupted audio context and arrangement timeline.
  - Added focused scene-transition coverage and extended E2E coverage through the
    active match. Updated client, architecture, service, and user documentation.
  - Validation: ESLint, strict TypeScript, 19 Vitest tests, production build,
    real-stack Playwright, strict MkDocs, and `git diff --check` pass. Chromium's
    Web Audio diagnostics confirmed one running real-time context with oscillator,
    filter, delay, compressor, convolution, and percussion nodes and no console
    errors after welcome → lobby → match transitions.
  - Status: completed on branch `feat/vite-react-frontend`.

- [2026-12-14] Fixed backend container startup when Alembic imports SQLAlchemy asyncio. Declared the asyncio extra in the runtime dependencies and lockfile so greenlet is installed. Rebuilt the backend and verified /api/health through Nginx.

- [2026-12-14] Completed server-controlled hit freeze and feedback for humans and
  bots. Added local shake, vignette, vibration and independently mutable hit sound.
  Server format, lint, type checks and unit tests passed (133 passed, 1 skipped).
  Client lint, type checks, 20 unit tests and production build passed.
- [2026-12-14] Completed 2-second freeze, 3-second cooldown from impact, pulsing
  fighters and scoring ding. Server checks passed (133 tests, 1 skipped). Client
  checks passed (21 tests and production build), including trades and self-hits.
- [2026-12-14] Verified independent freeze cooldowns for human and bot opponents
  with staggered hits in a room ticker regression test. Server formatting, lint,
  type checks and unit tests passed (134 passed, 1 skipped).
- [2026-12-14] Fixed repeat scoring on targets in cooldown. Reproduced the
  extra point with staggered bot and human hits. Verified score eligibility
  returns at three seconds. Server checks passed (134 tests, 1 skipped).
- [2026-12-14] Completed scoring confirmation and cooldown UI refinements.
  Added simultaneous-impact and timer coverage. Corrected overlapping labels
  and a hidden mobile sound button after Chromium review. Server checks passed
  (135 tests, 1 skipped), client lint, types, 21 tests and production build passed.
  Playwright registration through lobby passed. Controlled 1280px and 390px
  browser checks passed including mute and unmute. Verified score consistency
  over 345 live snapshots with no browser errors.
- [2026-12-26] Replaced the FROZEN label with a draining red freeze ring.
  Client lint, build, 21 client tests and 21 room ticker tests passed.
  Rebuilt local services and verified both health endpoints and the new bundle.
- [2026-12-26] Removed opponent hit text and countdown. Normal labels remain
  throughout freeze and recovery. Client lint, build and 21 tests passed.
- [2026-12-26] Repeat hits during freeze and amber recovery now leave both
  scores unchanged. Reproduced three failing cases before the fix. Server unit
  suite passed (135 passed, 1 skipped). Local server rebuilt and health checked.
- [2026-12-26] Added 14 Canvas renderer tests for local and opponent hit rings.
  All 35 client tests, lint and type checks passed. A temporary static red ring
  and solid amber ring triggered the expected eight failures.
- [2026-12-26] Fixed the mixed integer and float arguments to max in the
  freeze fraction regression test after Pyrefly flagged them in PR #15.

- [2026-12-26] Unified simulation defaults. Training now uses the Docker game’s
  20-unit projectile radius and explicit three-tick spawn delay. Its CLI keeps
  the 30-second round override.
- [2026-12-26] Routed human, bot, and RL controls through PlayerAction.
  Server suite passed (135 passed, 1 skipped), including stale input rejection.
- [2026-12-26] Split GameState from RoomSession. Multiplayer now builds score
  batches and tracks network connections, input sequences, and run identity.
  Server checks passed (135 passed, 1 skipped).
- [2026-12-26] Extracted GameSimulation.step for RoomTicker and ArenaEnv. Added
  a per-tick parity test covering a 40-unit hit, recovery, held input, projectile
  delay, a heuristic bot and standings. Server checks passed (136 passed,
  1 optional model test skipped). Updated architecture and training diagrams.
- [2026-12-26] Pinned the optional game-server training group to the published
  rl-sandbox v0.2.1 wheel. This restores rl_sandbox.models missing from v0.2.0.
  Verified the wheel checksum, lockfile, frozen training install and imports.
  All 137 server tests passed and a one-episode CLI run saved a checkpoint.

- [x] [2026-12-27 18:30 UTC] Upgraded the training wheel to rl-sandbox v0.3.0 and added an isolated CI job for trainer, policy and checkpoint integration. All 142 local unit and training tests passed.

- [x] [2026-12-27 23:29 UTC] Upgraded the optional training wheel to rl-sandbox v0.4.0, exposed evaluation settings and checked EpisodeContext ordering at real arena resets. All 153 local server unit and training tests passed.

- [x] [2026-12-27 23:54 UTC] Added on-demand ArenaEnv snapshots and verified live-room parity, independence across ticks and zero entity snapshot calls during headless steps. All 157 local unit and training tests passed.

- [x] [2026-12-28 00:48 UTC] Added optional in-memory recording with independent training and evaluation selection. All 173 server unit and training tests passed. A seeded run produced identical weights with capture off and on.

- [x] [2026-12-28 01:47 UTC] Moved the active recording, step collection, completion and discard into EpisodeRecorder. Added four direct lifecycle tests. All 177 local server unit and training cases passed.

- [x] [2026-12-28 02:01 UTC] Added opt-in compressed training recordings, run metadata, metrics and direct episode reads. All 180 unit and training cases passed locally.

- [x] [2026-12-28 03:06 UTC] Decoupled ArenaCanvas from GameStore through FrameSource. Tested live interpolation, paused and reversed time, source changes and cleanup. Client lint, type checking, 37 unit tests and production build passed.

- [x] [2026-12-28 03:14 UTC] Stage 7 added the recording API. Server and client tests passed.

- [x] [2026-12-28 03:17 UTC] Stage 8 added browser replay. Fresh batch Playwright and local suites passed.

- [x] [2026-12-28 03:19 UTC] Stage 9 tested live capture, disconnects, saved tick continuity and follow mode.

- [x] [2026-12-28 03:21 UTC] Stage 10 added analytics and comparison tests. All three browser tests and local suites passed.

- [x] [2026-12-28 03:25 UTC] Stage 11 verified exact decisions, seeded checkpoint parity and interactive policy breakdowns.

- [x] [2026-12-28 03:27 UTC] Verified direct archive lookup, agent labels, movement trails, fullscreen controls and mobile episode switching with all local suites.

- [x] [2026-12-28 03:30 UTC] Documented the end-to-end training, checkpoint, replay and live paths. Rendered all six Mermaid diagrams and checked a 100-episode live run.

- [x] [2026-12-28 14:31 UTC] Upgraded RL Sandbox to v0.5.0 and replaced the network hook with on_decision. Verified 187 server and training tests, 41 client tests, five browser tests and exact parity with a seeded v0.4.0 run.

- [x] [2026-12-28 15:17 UTC] Added starting layouts and a corner escape task. Verified 195 tests, lint, formatting, types, five recorded games and a scripted escape.

- [x] [2026-12-28 16:22 UTC] Extract shared simulation lifecycle, implement DodgeEnv and test the noisy targeting drill. Verified 215 Python tests, 41 client tests, five browser tests and seven diagrams. Added the curriculum and ran 500 episodes.

- [x] [2026-12-28 21:36 UTC] Add optional movement entropy to Arena Fighter's policy and trainer against the released RL Sandbox wheel.

- [x] [2026-12-28 22:13 UTC] Composed DodgeEnv from launch, guidance and reward settings for straight, homing and pursuit practice. Updated the viewer, pipeline diagrams and curriculum. Verified 233 Python and 41 client tests.

- [x] [2026-12-28 22:24 UTC] Integrated PR #28 into #29 and added local batch updates. Verified 247 tests and 17 training games per dodge preset with batch size 8, entropy weight 0.05, 24 saved games and three reloadable checkpoints.

- [x] [2026-12-29 12:45 UTC] Saved RL experiment 001 with matched metrics, graph and final replay. Verified the local 65k restart and 65k/70k greedy replays.

- [x] [2026-12-29 12:51 UTC] Expanded experiment 001 with REINFORCE, June baselines, six curriculum stages, training curves, behaviour and limitations. Checked the 70,000 source episodes and documentation links.

- [x] [2026-12-29 13:06 UTC] Restructured the RL experiment log into 14 records, added a reusable template and methodology, and verified links, metrics, graphs and replays.

- [x] [2026-12-29 15:58 UTC] Doubled the default firing cooldown to one second. Verified 194 unit and 53 training integration tests. Replayed the combat curriculum from 30k and documented matched evaluations in experiment 014.

- [x] [2026-12-29 20:10 UTC] Integrated the experiment 001 65k policy into Agent Duel. Verified 1,800 PyTorch decisions, 312 automated tests, a full authenticated match, seat reservation and saved score history.

- [x] [2026-12-29 20:43 UTC] PR 31 review. Build player snapshots once per tick and test both bot and opponent velocity. Verified 250 tests and 1,800 decisions against PyTorch.

- [x] [2026-12-29 20:47 UTC] Named the Agent Duel bot REINFORCE 65K on the lobby card, canvas, leaderboard and standings. Client checks and 44 tests passed.
