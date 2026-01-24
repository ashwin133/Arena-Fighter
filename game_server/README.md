# game_server/

Authoritative game server (WebSocket) for Arena Fighter.

Run locally (dev)
```bash
# install deps
uv pip install --system -e . pytest ruff pyrefly

# run server
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Endpoints
- `GET /health` — health check.
- `WS /ws` — WebSocket handshake (expects HELLO with `run_id` + `game_token`).

Tests
- `python -m pytest tests/unit`
- `uv run poe type-check`
- `uv run poe lint`
