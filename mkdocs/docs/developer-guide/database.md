# Database

## Technology Stack

- **PostgreSQL 16** (alpine) — production database
- **SQLAlchemy 2.0** async ORM — data access
- **asyncpg** — async PostgreSQL driver
- **Alembic** — schema migrations
- **SQLite + aiosqlite** — unit test database

## Connection

The async engine is configured via `DATABASE_URL`:

```
# Docker Compose (production-like)
postgresql+asyncpg://postgres:postgres@postgres:5432/arena

# Unit tests
sqlite+aiosqlite:///./arena.db
```

## Alembic Migrations

Migrations live in `backend/migrations/` and are under source control.

### Creating a Migration

```bash
cd backend
uv run alembic revision --autogenerate -m "add player_scores table"
```

### Applying Migrations

```bash
# Manual
cd backend
uv run alembic upgrade head

# Automatic (Docker)
# The backend Dockerfile runs `alembic upgrade head` at container startup
```

### Migration Best Practices

- Always review auto-generated migrations before committing
- Test migrations against a clean database
- Keep migrations reversible when possible (`downgrade` method)
- Index foreign keys and frequently queried columns

## Async SQLAlchemy Patterns

### Session Factory

```python
# backend/app/db/setup_db.py
async_engine = create_async_engine(settings.database_url, echo=settings.db_echo)
async_session = async_sessionmaker(async_engine, expire_on_commit=False)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session
```

### Query Pattern

```python
# Select with filter
result = await db.execute(
    select(PlayerScore)
    .where(PlayerScore.user_id == user_id)
    .order_by(PlayerScore.score.desc())
    .limit(20)
)
rows = list(result.scalars())
```

### Insert Pattern

```python
# Single insert
db.add(new_user)
await db.commit()
await db.refresh(new_user)

# Bulk insert
db.add_all(score_rows)
await db.commit()
```

## Schema

See [Data Models](../modules/backend/data-models.md) for the full ER diagram and table definitions.
