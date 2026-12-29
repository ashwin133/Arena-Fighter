# game_server/

Authoritative game server (WebSocket) for Arena Fighter.

Run locally (dev)
```bash
# install deps
uv pip install --system -e . pytest ruff pyrefly

# run server
GAME_SERVER_LOG_LEVEL=DEBUG uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Endpoints
- `GET /health` — health check.
- `WS /ws` — WebSocket handshake (expects HELLO with `run_id` + `game_token`).

Current behavior
- Each lobby has an in-memory room. The backend issues a token for the selected lobby.
- JWT subject claim: the game token user id is read from `JWT_ID_FIELD` (default `sub`); this must match the backend's token claim name.

Tests
- `uv run poe unit-tests`
- `uv run poe integration-tests` (requires running backend + postgres + game_server)
- `uv run poe type-check`
- `uv run poe lint`

Docker
- Build: `docker build -t arena-game-server .`
- Run: `docker run --rm -p 8001:8001 arena-game-server`

Runtime tuning without rebuild
- The compose setup mounts `game_server/game_server.env` into the container and sets `GAME_SERVER_ENV_FILE=/app/game_server.env`.
- Edit `game_server/game_server.env` to tune movement/combat/round values.
- Score persistence reporting is configured here as well (`SERVICE_SECRET`, `BACKEND_BASE_URL`).
- Nested config overrides are strict: if you set a nested section (`MOVEMENT__*`, `COMBAT__*`), define all required keys for that section in the env file.
- Apply changes with container restart only (no image rebuild):
  - `docker compose restart game_server`

## Agent Duel

Sign in, select **Agent Duel** and enter the arena. This shared room reserves one seat for REINFORCE 65K. One human can play at a time. The other three lobbies retain their rule-based bots.

[Experiment 001](training/experiments/001-self-play/README.md) supplied the frozen 65k policy. It had the highest mean score margin (+7.56) among eight candidates in a local one-second cooldown comparison. Each played 96 full 60-second rounds against easy, medium and hard bots with the same 32 starts per difficulty. It won 95 of 96 games. Human performance is unmeasured.

The server loads `app/room/duel_65k.npz` once per room. Every six active ticks it encodes the 114 inputs, runs the two hidden layers and picks the highest-scoring action. The training clock input saturates at 30 seconds. Gameplay continues for the full round. There is no online learning.

To try another checkpoint with the **same input layout and action order**, run this from `game_server` and rebuild the server. The training group is needed only for export.

```sh
uv run --group training python -m training.export_duel /path/to/checkpoint.pt app/room/duel_65k.npz
```

Update the checkpoint label and reference actions when replacing the shipped policy. For a different control algorithm, implement `BotControlStrategy.decide` and select the strategy in `app/room/bot_configs.py`.
