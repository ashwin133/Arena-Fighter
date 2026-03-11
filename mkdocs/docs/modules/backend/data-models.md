# Data Models

## ER Diagram

```mermaid
erDiagram
    users {
        string id PK "UUID (36 chars)"
        string email UK "max 255 chars"
        string password_hash "max 255 chars"
        timestamp created_at "server_default: now()"
    }

    player_scores {
        string id PK "UUID (36 chars)"
        string user_id FK "→ users.id (CASCADE)"
        string run_id "max 64 chars"
        int score "round-end score"
        timestamp recorded_at "server_default: now()"
    }

    users ||--o{ player_scores : "has many"
```

## User Model

Table: `users`

| Column | Type | Constraints | Description |
|--------|------|------------|-------------|
| `id` | `String(36)` | PK, default UUID | User identifier |
| `email` | `String(255)` | UNIQUE, NOT NULL, indexed | Login email |
| `password_hash` | `String(255)` | NOT NULL | bcrypt hash |
| `created_at` | `DateTime(tz)` | NOT NULL, server_default `now()` | Registration time |

Defined in: `backend/app/db/models/user.py`

## PlayerScore Model

Table: `player_scores`

| Column | Type | Constraints | Description |
|--------|------|------------|-------------|
| `id` | `String(36)` | PK, default UUID | Score record identifier |
| `user_id` | `String(36)` | FK → `users.id` (CASCADE), indexed | Player who earned the score |
| `run_id` | `String(64)` | NOT NULL | Lobby/run identifier (e.g., `lobby-2`) |
| `score` | `Integer` | NOT NULL | Score at round end |
| `recorded_at` | `DateTime(tz)` | NOT NULL, server_default `now()` | When the round ended |

Defined in: `backend/app/db/models/player_score.py`

## Indexes

- `users.email` — Unique index for login lookups
- `player_scores.user_id` — Index for score history queries

## Migrations

Migrations are managed by Alembic and stored in `backend/migrations/`. The backend Docker container runs `alembic upgrade head` at startup to ensure schema is current.
