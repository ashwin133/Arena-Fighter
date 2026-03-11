# Backend Testing

## Running Tests

```bash
cd backend

# Unit tests only
uv run poe unit-tests

# Integration tests (requires Docker containers running)
uv run poe integration-tests

# Full validation pipeline
uv run poe validate    # ruff format + ruff check + pyrefly + unit tests
```

## Test Structure

```
backend/tests/
├── unit/
│   ├── test_auth.py          # Registration, login, JWT validation
│   ├── test_runs.py          # Run creation, lobby listing
│   ├── test_scores.py        # Score ingestion, history retrieval
│   └── test_settings.py      # Configuration loading
└── integration/
    └── ...                    # Tests requiring live Postgres
```

## Patterns

- **Test client**: `httpx.AsyncClient` with `ASGITransport` for async endpoint testing
- **Database**: Unit tests use SQLite in-memory; integration tests use Postgres
- **Fixtures**: Shared fixtures in `conftest.py` for database sessions, test users, and auth tokens
- **Assertions**: Direct response status code and JSON body checks

## Example

```python
async def test_login_returns_token(client, registered_user):
    response = await client.post("/api/auth/login", json={
        "email": registered_user.email,
        "password": "testpassword",
    })
    assert response.status_code == 200
    assert "access_token" in response.json()
```
