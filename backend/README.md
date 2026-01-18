# backend/

This folder will contain the Python backend service for the Arena Fighter project.

Purpose
- Hold FastAPI application code, requirements, Dockerfile, tests, and tooling config.
- Provides a minimal `GET /api/health` endpoint as a POC.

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
- `poe tests` — run pytest excluding docker-marked tests.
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
- DB engine/session factory lives in `app/db.py`; settings come from `app/config.py`.
- Auth config: set `JWT_SECRET`, optional `JWT_ALGORITHM` (default HS256), and `ACCESS_TOKEN_EXP_MINUTES` (default 60) for issued tokens. Auth routes live under `/api/auth`.

Integration test against running container
- With the backend container running on localhost:8000, run `python -m pytest -m docker tests/integration/test_health_live.py`.
- You can override the URL with `BACKEND_BASE_URL=http://localhost:8000`.
- To run only unit tests (skip docker/integration), use `python -m pytest -m "not docker"`.
