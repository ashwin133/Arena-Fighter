# Troubleshooting

## Health Checks

| Service | Endpoint | Expected |
|---------|----------|----------|
| Backend | `GET http://localhost:8000/api/health` | `{"status": "ok"}` |
| Game Server | `GET http://localhost:8001/health` | `{"status": "ok", "service": "game_server"}` |
| Nginx | `GET http://localhost:8080/api/health` | Proxied backend health |

```bash
curl http://localhost:8000/api/health
curl http://localhost:8001/health
```

## Common Issues

### Services won't start

**Symptom**: `docker compose up` fails or services restart repeatedly.

**Check**:

1. Port conflicts: Ensure ports 5432, 8000, 8001, 8080 are free
2. Docker daemon running: `docker info`
3. Build errors: `docker compose build --no-cache`

### Database connection errors

**Symptom**: Backend logs `could not connect to server`.

**Fix**: Ensure PostgreSQL is running and healthy:

```bash
docker compose ps postgres
docker exec <container> pg_isready -U postgres
```

The backend depends on `postgres` but there's no health check wait — it may need a restart after Postgres initializes.

### WebSocket won't connect

**Symptom**: Client shows "WebSocket error" immediately.

**Causes**:

1. **Game token expired**: Tokens are valid for 60 seconds. Click "Play" again for a fresh token.
2. **JWT_SECRET mismatch**: Backend and game server must share the same `JWT_SECRET`.
3. **Nginx not proxying**: Check that `/ws` location is configured with upgrade headers.

### "Lobby full" error

**Symptom**: Can't connect to a lobby.

**Fix**: The lobby has reached `max_players`. Either:

- Wait for a player to disconnect
- Choose a different lobby
- Increase `max_players` (requires code change in both backend and game server)

### Scores not saving

**Symptom**: Score history is empty after playing rounds.

**Causes**:

1. **SERVICE_SECRET mismatch**: Check game server and backend have matching values.
2. **Backend unreachable**: Game server can't reach `BACKEND_BASE_URL`. Check logs.
3. **Round incomplete**: Scores only save at the end of a full 60-second round.

### Client shows "Waiting for players"

**Symptom**: Round never starts.

**Explanation**: The `waiting` phase persists until at least one human player connects. If you see this, the WebSocket connection may not have completed successfully. Check the WS indicator in the client UI.

## Viewing Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f game_server
docker compose logs -f backend

# Last N lines
docker compose logs --tail=50 backend
```

## Resetting State

```bash
# Restart all services (keeps data)
docker compose restart

# Full reset (destroys database)
docker compose down -v
docker compose up --build
```
