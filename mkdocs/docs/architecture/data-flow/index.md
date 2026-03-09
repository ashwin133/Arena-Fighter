# Data Flows

Detailed sequence diagrams for every major interaction path in Arena Fighter.

| Flow | Path | Description |
|------|------|-------------|
| [Authentication](auth.md) | Client → Backend → Postgres | User registration and login |
| [Run Creation](run-creation.md) | Client → Backend → JWT | Lobby selection and game token issuance |
| [WebSocket Handshake](ws-handshake.md) | Client → Game Server | HELLO → WELCOME exchange |
| [Game Loop](game-loop.md) | Client ↔ Game Server | INPUT → tick → state update |
| [Snapshot Broadcast](snapshot-broadcast.md) | Game Server → Clients | 20 Hz state broadcast |
| [Round Lifecycle](round-lifecycle.md) | Game Server internal | Phase transitions and round resets |
| [Score Persistence](score-persistence.md) | Game Server → Backend → Postgres | Round-end score reporting |
