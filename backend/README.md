# backend/

This folder will contain the Python backend service for the Arena Fighter project.

Purpose
- Hold FastAPI application code, Dockerfile, tests, and tooling config.
- Provides `/api/auth/*` auth routes, `/api/runs` creation, `/api/scores/*`, and `GET /api/health`.

Endpoints (current)
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/runs`
- `POST /api/scores/round` (service-auth)
- `GET /api/scores/history` (auth)
- `GET /api/health`
- `GET /db/url`

Tooling
- `pyproject.toml` configures Ruff, PyreFly (type checking), and Poe tasks.
- `uv.lock` is checked in for reproducible installs.

Run locally (dev)
```bash
# install deps
uv pip install --system -e . ruff pyrefly pytest

# run dev server
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# or use Poe tasks
uv run poe deploy-local
```

Development tooling conventions
- Formatter & linter: `ruff` (use `ruff format` to auto-format and `ruff check` to lint).
- Type checking: `PyreFly` via `poe type-check`.
- Lockfile: regenerate with `uv lock` after dependency changes; CI runs `uv lock --check` to enforce sync (installs still resolve from `pyproject.toml`).
- All backend code should include explicit type hints; avoid adding new untyped functions.
- Application version is sourced from `pyproject.toml` (overridable via `APP_VERSION` env) and exposed via the `/api/health` endpoint.
- Run these before committing and in CI as part of PR checks.

Poe tasks (selected)
- `poe unit-tests` — run pytest unit tests.
- `poe integration-tests` — run docker-marked tests.
- `poe format` / `poe format-check` — format or verify formatting with ruff.
- `poe lint` — ruff check.
- `poe type-check` — PyreFly type check.
- `poe compose-build-backend` / `poe compose-up-backend` / `poe compose-down` — helper wrappers around docker compose.

Docker (run locally)
- Build: `docker build -t arena-backend .`
- Run: `docker run --rm -p 8000:8000 arena-backend`
- Docker build installs from `pyproject.toml` via `uv pip install --system -e .`.
- Compose: `docker compose up --build` (from `backend/`) to build and run via `docker-compose.yml`.

Database configuration
- Configure `DATABASE_URL` (async URL, e.g., `postgresql+asyncpg://user:pass@host:5432/arena`); defaults to `sqlite+aiosqlite:///./arena.db` for local dev.
- Optional `DB_ECHO=1` enables SQLAlchemy engine echo.
- DB engine/session factory lives in `app/db/setup_db.py`; settings come from `app/settings/backend_config.py`.
- Engine/driver/pool/connection relationship:
  - The async driver (e.g., `asyncpg`, `aiosqlite`) is the library that speaks the DB protocol using async I/O.
  - The engine is SQLAlchemy’s high-level entry point; it is configured with the driver and owns the connection pool.
  - The pool manages live DB connections and hands them out to sessions/transactions on demand.
  - Each session checks out a connection from the pool and returns it when the unit of work finishes.
  - You can create multiple engines pointing at the same DB in one process, but each engine has its own pool, so this increases connection usage and overhead so is not recommended.
- ORM model notes:
  - An ORM-mapped class is a Python class tied to a database table; instances represent rows and attribute changes are persisted.
  - Add instances with `session.add(...)` / `session.add_all(...)`, then commit; in async code use `await db.commit()`.
  - An ORM-mapped attribute is a class attribute declared with `Mapped[...]` and `mapped_column(...)` (or a relationship) that SQLAlchemy persists to a table column.
  - `__tablename__` defines the database table name for a model class.
  - Add a new model by subclassing `Base`, setting `__tablename__`, and exporting it in `app/db/models/__init__.py` so Alembic can see it.
- Auth config: set `JWT_SECRET`, optional `JWT_ALGORITHM` (default HS256), and `ACCESS_TOKEN_EXP_MINUTES` (default 60) for issued tokens. Auth routes live under `/api/auth`.
- JWT subject claim: `JWT_ID_FIELD` defines the claim name used to store the user id inside access/game tokens (default `sub`); game server validation must use the same claim name.
- Run creation: `POST /api/runs` returns a fixed `run_id` (single-room MVP), the game server `ws_path`, and a short-lived `game_token`. Configure `GAME_SERVER_WS_PATH` and `GAME_TOKEN_EXP_SECONDS` if needed.
- Score persistence: game server posts minute-round score batches to `POST /api/scores/round` with `X-SERVICE-SECRET`; configure `SERVICE_SECRET` in backend and game_server to the same value.

Integration test against running container
- With the backend container running on localhost:8000, run `python -m pytest -m docker tests/integration/test_health_live.py`.
- You can override the URL with `BACKEND_BASE_URL=http://localhost:8000`.
- To run only unit tests (skip docker/integration), use `python -m pytest -m "not docker"`.
