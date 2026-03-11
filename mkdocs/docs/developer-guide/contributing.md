# Contributing

## Workflow

1. Create a feature branch from `master`
2. Make changes following the [coding standards](coding-standards.md)
3. Write tests (TDD: tests first, then implementation)
4. Run the full validation pipeline
5. Commit with proper message format
6. Open a pull request

## Branch Naming

```
feat/<short-description>    # New features
fix/<short-description>     # Bug fixes
docs/<short-description>    # Documentation
refactor/<short-description> # Code restructuring
```

## Commit Messages

Format: `<area>: <brief description>`

```
backend: add score history pagination
game_server: fix bot eviction on human join
client: render countdown timer in overlay
docs: add WebSocket protocol reference
```

## Pre-Merge Checklist

- [ ] All unit tests pass (`uv run poe unit-tests`)
- [ ] Code formatted (`uv run poe format` or `ruff format`)
- [ ] Lint clean (`uv run poe lint` or `ruff check`)
- [ ] Type check clean (`uv run poe type-check` or `pyrefly check`)
- [ ] No committed secrets (`.env`, credentials, etc.)
- [ ] `.ai_agents/task.md` updated with timestamped entry

## CI Pipeline

For Python services, the CI pipeline runs:

```
ruff format → ruff check → pyrefly check → pytest
```

All steps must pass before merging.

## Rules

- Never commit `.env` files or secrets
- No `# noqa` suppressions without approval
- Keep changes focused — one concern per PR
- Update documentation when changing behavior
- All tests must pass before merging
