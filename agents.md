# Agent Onboarding — agents.md (top-level)

This file is the top-level agent onboarding doc and SHOULD be read first by any agent working on this project.

Every agent MUST:
1. Read this file.
2. Read `.ai_agents/understanding.md` fully.
3. Read `.ai_agents/task.md` to learn current progress and next actions.
4. Read `.ai_agents/coding_guidelines.md` for development conventions.

Operational rules
- Before making changes: ensure tasks and understanding are up-to-date.
- After making changes: update `/.ai_agents/task.md` and append to `/.ai_agents/understanding.md` if architecture/design changed.
- Keep changes small and documented.
- Do not commit secrets.

Communication
- If uncertain about requirements, ask clarifying questions before implementing major changes.
- Log decisions and rationale in `.ai_agents/understanding.md`.

Failure modes
- If a new agent cannot pass tests or run the dev environment, they must update `.ai_agents/task.md` describing reproduction steps and blockers.

Notes
- This top-level file exists so repository-entry-point scanners and simple agents (that only read repo root) will see onboarding instructions immediately.
