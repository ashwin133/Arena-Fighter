# Known Issues

## Architecture Constraints

### Single-Host Deployment
The current architecture runs all services on a single Docker Compose host. Rooms are stateful and in-memory — there is no mechanism for distributing rooms across multiple game server instances.

### Static Lobby Definitions
Lobbies are hardcoded in both the backend (`routes/runs.py`) and game server (`main.py`). Adding or modifying lobbies requires code changes in both services.

### No Client-Side Prediction
The client renders only server-authoritative snapshots. There is no client-side prediction or input reconciliation, which means players experience the full round-trip latency as visual delay.

### No Line-of-Sight for Bots
Bot targeting does not account for obstacles. LOS is always `true`, so bots can "see through walls" (though obstacles are not currently modeled).

## Protocol Limitations

### Full Snapshots Only
Every snapshot broadcast contains the complete world state (all players, all projectiles). There is no delta compression, which increases bandwidth usage as player count grows.

### No Spectator Mode
The `role: spectator` field is defined in the JWT payload design but not implemented. All connected clients must be active players.

### No Game Over Message
The `GAME_OVER` message type is mentioned in earlier documentation but is not currently used. Rounds cycle indefinitely via the phase machine.

## Security Notes

### Dev Secrets in Defaults
`JWT_SECRET` and `SERVICE_SECRET` have hardcoded defaults (`dev-secret-change-me`, `dev-service-secret`). These must be changed for any non-local deployment.

### No HTTPS
TLS termination is not configured. Local development uses plain HTTP/WS. Production requires HTTPS/WSS configuration at the nginx or load balancer layer.

### No Rate Limiting on REST API
While WebSocket INPUT messages are rate-limited, the REST API endpoints (login, register, run creation) have no rate limiting beyond what FastAPI provides by default.
