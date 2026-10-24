# Databases and this repo

## What a database is
A database stores structured data so it can be safely written, queried, and
updated by many clients over time. It provides durability, indexing, and
consistency guarantees that you do not get from plain files.

## Common database types (high level)
- Relational (SQL): tables with rows/columns, strong schema, joins; good for
  structured data and clear relationships. Example: Postgres.
- Document (NoSQL): JSON-like documents, flexible schema; good for fast
  iteration or nested data. Example: MongoDB.
- Key-value: simple key -> value lookups; great for caching. Example: Redis.
- Columnar / analytics: optimized for large scans and aggregates. Example:
  ClickHouse, BigQuery.
- Graph: optimized for relationship traversals. Example: Neo4j.

This project uses a relational database (Postgres in Docker, SQLite by
default for local dev) because auth and game runs are relational data.

## ORM (Object-Relational Mapper) in plain terms
An ORM lets you treat database rows as Python objects. Instead of writing SQL
for every query, you define classes and use Python to read/write data; the ORM
translates that into SQL under the hood.

## SQLAlchemy in this repo
SQLAlchemy is the ORM and database toolkit used here. It provides:
- Model definitions for tables (classes with column definitions).
- A database engine + sessions for running queries.
- Metadata that represents the current expected schema.

## Database URL format
The database connection string (e.g., `DATABASE_URL`) tells SQLAlchemy which
driver, host, and database to use. It typically looks like:

`dialect+driver://user:password@host:port/database`

Examples:
- Postgres (async): `postgresql+asyncpg://postgres:postgres@postgres:5432/arena`
- SQLite (async file): `sqlite+aiosqlite:///./arena.db`

## Engines, async engines, and connections
SQLAlchemy uses an engine as the entry point for database communication.

- Engine: a factory for DB connections and the core interface for executing
  SQL; in sync code it uses blocking I/O.
- AsyncEngine: the async counterpart created with `create_async_engine(...)`
  and used with async drivers like `asyncpg` or `aiosqlite`. It allows `await`
  on DB operations without blocking the event loop.
- Connection: an actual DB connection obtained from an engine. Sessions use
  connections under the hood to execute queries.

In this repo, `backend/app/db/setup_db.py` creates a single `AsyncEngine` and
an `AsyncSession` factory. Each request gets a session (via `get_db`), which
borrows a connection from the engine’s pool to run queries.

## Alembic in this repo
Alembic is the migration tool for SQLAlchemy. It:
- Generates migration scripts that change schema over time.
- Tracks the current migration version in the DB (`alembic_version` table).
- Can apply or roll back migrations in a controlled order.
It is designed for schema changes but can include explicit data migrations if
you write them in a migration script.

## How SQLAlchemy, Alembic, and the DB tie together here
This repo uses SQLAlchemy models as the source of truth for the expected
schema, while the database stores the actual schema and data. The connection
between them works like this:

- Models (e.g., `backend/app/db/models/user.py`) define tables and columns.
- `Base.metadata` (from `backend/app/db/setup_db.py`) registers all models.
- The async engine/session connects to `DATABASE_URL` and maps rows to model
  instances when queries run.
- Alembic reads `Base.metadata` (via `backend/alembic/env.py`) to generate
  schema migrations so the database matches the models.

Key idea: models describe what the schema should be, the DB holds the real
schema + data, and Alembic migrations keep them in sync. If you change a
model, you should create/apply a migration so the DB matches.

## Where data lives in Docker
When running via `docker-compose.yml`, Postgres stores its data in a named
volume:

- `pgdata:/var/lib/postgresql/data`

That means a container crash or restart does not delete data. Data is lost
only if the volume is removed (for example, `docker compose down -v` or manual
volume deletion).

## SQL cheatsheet (quick reference)
Basic shape:

```
SELECT columns
FROM table
WHERE condition
ORDER BY column ASC|DESC
LIMIT n;
```

Common patterns:
- Select all rows: `SELECT * FROM users;`
- Filter: `SELECT * FROM users WHERE email = 'a@example.com';`
- Count: `SELECT COUNT(*) FROM users;`
- Distinct values: `SELECT DISTINCT email FROM users;`
- Insert: `INSERT INTO users (id, email) VALUES ('id1', 'a@example.com');`
- Update: `UPDATE users SET email='b@example.com' WHERE id='id1';`
- Delete: `DELETE FROM users WHERE id='id1';`
- Join: `SELECT u.email, r.id FROM users u JOIN runs r ON r.user_id = u.id;`

Placeholders (parameterized queries):
- Postgres (asyncpg style): `WHERE email = $1`
- SQLite (SQLAlchemy text): `WHERE email = :email`
