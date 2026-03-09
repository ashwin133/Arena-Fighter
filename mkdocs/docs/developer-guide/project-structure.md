# Project Structure

```
arena-fighter/
├── backend/                        # FastAPI REST API
│   ├── app/
│   │   ├── main.py                 # FastAPI app, lifespan, router registration
│   │   ├── auth/
│   │   │   ├── encrypter.py        # Password hashing, JWT creation/validation
│   │   │   ├── schemas.py          # Pydantic auth request/response models
│   │   │   └── user_authenticators.py  # User lookup, credential verification
│   │   ├── db/
│   │   │   ├── setup_db.py         # Async engine, session factory, Base
│   │   │   └── models/
│   │   │       ├── user.py         # User ORM model
│   │   │       └── player_score.py # PlayerScore ORM model
│   │   ├── routes/
│   │   │   ├── auth.py             # /api/auth/* endpoints
│   │   │   ├── runs.py             # /api/runs endpoints + lobby definitions
│   │   │   ├── scores.py           # /api/scores/* endpoints
│   │   │   └── health.py           # /api/health endpoint
│   │   ├── settings/
│   │   │   ├── backend_config.py   # Settings (pydantic-settings)
│   │   │   └── logging_config.py   # Logging setup
│   │   └── utils/
│   │       └── file_system_utils.py
│   ├── migrations/                 # Alembic migration scripts
│   ├── tests/
│   │   ├── unit/                   # Unit tests (SQLite in-memory)
│   │   └── integration/           # Integration tests (live Postgres)
│   ├── pyproject.toml             # Dependencies, tool config
│   └── Dockerfile
│
├── game_server/                    # Authoritative WebSocket simulation
│   ├── app/
│   │   ├── main.py                 # FastAPI app, WS endpoint, room lifecycle
│   │   ├── settings.py             # GameServerSettings (nested env vars)
│   │   ├── protocol.py             # Pydantic WS message schemas
│   │   ├── tokens.py               # GameTokenValidator
│   │   ├── receivers.py            # PlayerEventReceiver (input loop)
│   │   ├── logging_config.py       # Logging setup
│   │   ├── game_objects/
│   │   │   ├── player.py           # Player + Bot entities
│   │   │   └── room.py             # GameRoom facade
│   │   └── room/
│   │       ├── ticker.py           # RoomTicker (60 Hz loop)
│   │       ├── snapshots.py        # RoomSnapshotBroadcaster (20 Hz)
│   │       ├── state.py            # RoomState (shared mutable state)
│   │       ├── clock.py            # RoomClock (elapsed timers)
│   │       ├── arena.py            # Arena bounds + clamping
│   │       ├── config.py           # MovementConfig, CombatConfig, RoundConfig
│   │       ├── player_system.py    # Player physics
│   │       ├── projectile_system.py # Projectile movement + collision
│   │       ├── score_system.py     # Hit scoring
│   │       ├── bot_system.py       # Bot spawning + control
│   │       ├── bot_models.py       # BotControlStrategy protocol, data models
│   │       ├── bot_strategies.py   # Concrete bot strategies
│   │       ├── bot_configs.py      # Per-lobby bot configuration
│   │       ├── round_system.py     # Round phase machine
│   │       ├── round_phase.py      # RoundPhase enum
│   │       ├── round_score_reporter.py  # Async score POST
│   │       ├── round_standings.py  # Top-N standings builder
│   │       ├── spawn_strategy.py   # Deterministic spawn positions
│   │       ├── projectile_ids.py   # Projectile ID generator
│   │       └── combat_payload.py   # Combat config → snapshot payload
│   ├── game_server.env             # Runtime tunables (mounted by Docker)
│   ├── tests/
│   │   ├── conftest.py             # Shared fixtures
│   │   ├── unit/
│   │   └── integration/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── client/                         # Browser client (no build step)
│   ├── index.html                  # HTML shell
│   ├── app.js                      # Main orchestration
│   ├── style.css                   # Styles
│   ├── lib/
│   │   ├── api.js                  # HTTP helpers
│   │   ├── ws.js                   # WebSocket client
│   │   ├── inputs.js               # Input vector computation
│   │   ├── keyboard.js             # Key mapping
│   │   ├── render.js               # Canvas 2D rendering
│   │   ├── ui.js                   # DOM manipulation facade
│   │   ├── dom.js                  # DOM element references
│   │   ├── leaderboard.js          # Score display
│   │   ├── roundPhase.js           # Phase overlay builder
│   │   ├── combatRenderConfig.js   # Server-synced sizing
│   │   ├── time.js                 # Time formatting
│   │   ├── config.js               # Client config constants
│   │   ├── constants.js            # Message type constants
│   │   └── types.js                # JSDoc type definitions
│   ├── tests/
│   │   └── e2e/
│   │       └── client.spec.js      # Playwright E2E tests
│   ├── eslint.config.js
│   ├── vitest.config.js
│   ├── playwright.config.js
│   └── package.json
│
├── nginx/
│   └── default.conf                # Nginx routing config
│
├── mkdocs/                         # Documentation site
│   ├── mkdocs.yml
│   ├── requirements.txt
│   ├── Dockerfile
│   └── docs/                       # Markdown source
│
├── docker-compose.yml              # Full-stack orchestration
├── CLAUDE.md                       # Claude Code instructions
├── README.md                       # Project overview
└── .ai_agents/                     # Agent onboarding files
    ├── understanding.md
    ├── coding_guidelines.md
    └── task.md
```
