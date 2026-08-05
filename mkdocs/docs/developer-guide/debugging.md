# Debugging

## State Logging

The game server logs room state at a configurable interval:

```
STATE_LOG_INTERVAL_SECONDS=5.0
```

This logs player positions, scores, and round phase every 5 seconds. Set to `0` to disable.

## WebSocket Debugging

### Client-Side

Use the browser Network tab and filter for `WS`. Invalid payload diagnostics are
logged in Vite development mode and shown as a readable connection error in the UI.

### Server-Side

Set the game server log level to DEBUG:

```bash
GAME_SERVER_LOG_LEVEL=DEBUG
```

This logs:

- HELLO message reception and token validation
- Player registration and unregistration
- Connection replacements (reconnects)
- Score batch submissions
- Round phase transitions

### Browser DevTools

1. Open Network tab → filter by "WS"
2. Click the `/ws` connection
3. Messages tab shows all sent/received frames
4. Invalid schema diagnostics appear in the Console during local Vite development

## Common Issues

### "WebSocket closed immediately"

**Cause**: Invalid or expired game token.

**Fix**: Ensure the token is used within 60 seconds of creation. Check that `JWT_SECRET` matches between backend and game server.

### "Lobby full" on connect

**Cause**: The lobby has reached `max_players` and all slots are occupied by human players (no bots to evict).

**Fix**: Wait for a player to disconnect, or use a larger lobby.

### Players not moving

**Cause**: The round phase is not `active` (could be `waiting`, `round_end`, or `countdown`).

**Fix**: Check the snapshot `phase` field. Simulation only runs during `active` phase.

### Scores not persisting

**Cause**: The `BackendRoundScoreReporter` is failing silently.

**Fix**: Check game server logs for "Failed to persist round scores" errors. Verify:

- `BACKEND_BASE_URL` is reachable from the game server container
- `SERVICE_SECRET` matches between game server and backend

### Docker networking issues

**Cause**: Services can't reach each other by hostname.

**Fix**: Ensure all services are in the same Docker Compose network (default bridge). Service names (`backend`, `game_server`, `postgres`) are DNS hostnames within the network.

## Health Checks

| Service | Endpoint | Expected |
|---------|----------|----------|
| Backend | `GET /api/health` | `{"status": "ok"}` |
| Game Server | `GET /health` | `{"status": "ok", "service": "game_server"}` |
| PostgreSQL | `pg_isready -U postgres` | Exit code 0 |

```bash
# Quick health check
curl http://localhost:8000/api/health
curl http://localhost:8001/health
docker exec arena-fighter-postgres-1 pg_isready -U postgres
```

## Docker Logs

```bash
# All services
docker compose logs -f

# Single service
docker compose logs -f game_server

# Last 100 lines
docker compose logs --tail=100 backend
```
