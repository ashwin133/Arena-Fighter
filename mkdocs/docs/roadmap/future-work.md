# Future Work

## Near-Term

### RL Training Pipeline
Use the game server's deterministic simulation as a training environment for reinforcement learning agents. The `BotControlStrategy` protocol already provides the interface for plugging in RL-trained policies.

### TypeScript Migration
Migrate the client from vanilla JavaScript to TypeScript for better type safety and IDE support. The current JSDoc annotations provide a foundation for gradual migration.

### Spectator Mode
Implement the `role: spectator` JWT claim so clients can connect to watch games without being active players. Spectators receive snapshots but cannot send INPUT messages.

### Delta Compression
Replace full-state snapshots with delta encoding to reduce bandwidth. Only send changed player positions and new/removed projectiles.

## Medium-Term

### Room Sharding
Support distributing rooms across multiple game server instances. Requirements:
- Sticky sessions or room-to-server routing
- Shared state store for lobby capacity
- Cross-instance matchmaking

### Matchmaking
Add skill-based matchmaking for human-vs-human matches. Track player ELO or similar rating derived from round scores.

### Obstacles
Add static obstacles (walls, barriers) to the arena. Requires:
- Server-side collision detection with rectangular obstacles
- Client-side obstacle rendering
- Bot LOS checks that account for obstacles

### Leaderboard API
Implement daily and all-time leaderboard endpoints using aggregate queries on `player_scores`.

## Long-Term

### Production Deployment
- TLS termination (nginx or cloud load balancer)
- Container orchestration (Kubernetes or ECS)
- Secret management (Vault or cloud KMS)
- Database connection pooling (PgBouncer)
- Monitoring and alerting (Prometheus + Grafana)

### Multi-Region
Support players connecting to geographically close game servers to minimize latency.

### Client-Side Prediction
Implement input prediction and server reconciliation to reduce perceived latency. Requires:
- Client-side physics simulation
- Input buffer and rollback
- Snapshot interpolation
