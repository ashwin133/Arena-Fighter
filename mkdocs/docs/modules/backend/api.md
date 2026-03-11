# Backend API Reference

The backend exposes a REST API for authentication, lobby/run management, and score persistence.

For the full endpoint reference with request/response schemas, see the [Backend API Reference](../../api-reference/backend.md).

## Endpoint Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Create a new user account |
| `POST` | `/api/auth/login` | Authenticate an existing user |
| `GET` | `/api/auth/me` | Get current user profile |
| `GET` | `/api/runs/lobbies` | List available lobbies |
| `POST` | `/api/runs` | Create a run and get a game token |
| `POST` | `/api/scores/round` | Ingest round-end scores (service auth) |
| `GET` | `/api/scores/history` | Get user's score history |
| `GET` | `/api/health` | Health check |
