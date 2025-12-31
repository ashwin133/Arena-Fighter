# Agent Onboarding — .ai_agents/agents.md

This file is maintained for internal discoverability. The canonical, top-level onboarding file for automated scanners and external agents is `../agents.md` (repo root).

Please read the files in this order:
1. `agents.md` (repo root) — top-level onboarding for scanners and simple agents.
2. `.ai_agents/understanding.md` — detailed project understanding and protocol.
3. `.ai_agents/task.md` — current tasks, progress, and next steps.
4. `.ai_agents/coding_guidelines.md` — coding rules and conventions.

Operational rules
- Before making changes: ensure tasks and understanding are up-to-date.
- After making changes: update `.ai_agents/task.md` and append to `.ai_agents/understanding.md` if architecture/design changed.
- Keep changes small and documented.
- Do not commit secrets.

Communication
- If uncertain about requirements, ask clarifying questions before implementing major changes.
- Log decisions and rationale in `.ai_agents/understanding.md`.

Failure modes
- If a new agent cannot pass tests or run the dev environment, they must update `.ai_agents/task.md` describing reproduction steps and blockers.
