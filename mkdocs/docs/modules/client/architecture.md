# Client Architecture

## Module Map

```mermaid
graph TB
    subgraph "Entry Point"
        App["app.js<br/>State, event handlers,<br/>render loop"]
    end

    subgraph "Communication"
        API["lib/api.js<br/>HTTP helpers"]
        WS["lib/ws.js<br/>WebSocket client"]
    end

    subgraph "Input"
        Inputs["lib/inputs.js<br/>Move vector, fire state"]
        Keyboard["lib/keyboard.js<br/>Key mapping"]
    end

    subgraph "Rendering"
        Render["lib/render.js<br/>Canvas 2D drawing"]
        Combat["lib/combatRenderConfig.js<br/>Server-synced sizing"]
    end

    subgraph "UI"
        UI["lib/ui.js<br/>DOM facade"]
        DOM["lib/dom.js<br/>Element refs"]
        LB["lib/leaderboard.js<br/>Score rows"]
        RP["lib/roundPhase.js<br/>Phase overlays"]
        Time["lib/time.js<br/>Elapsed formatting"]
    end

    subgraph "Config"
        Config["lib/config.js"]
        Const["lib/constants.js"]
        Types["lib/types.js"]
    end

    App --> API
    App --> WS
    App --> Inputs
    App --> Keyboard
    App --> Render
    App --> Combat
    App --> UI
    App --> DOM
    App --> LB
    App --> RP
    App --> Time
    App --> Config
    App --> Const
```

## State Management

The client maintains a single `state` object in `app.js`:

```javascript
const state = {
  accessToken: null,       // JWT from login
  user: null,              // {id, email}
  ws: null,                // WebSocket instance
  runId: null,             // Current lobby/run ID
  gameToken: null,         // Short-lived game token
  inputSeq: 0,             // Monotonic input counter
  inputTimer: null,        // setInterval handle
  snapshot: null,          // Latest server snapshot
  tickHz: 60,              // Server tick rate
  snapshotHz: 20,          // Server snapshot rate
  arenaSize: {...},        // Arena dimensions
  renderConfig: {...},     // Rendering configuration
  currentPlayerId: null,   // This player's ID
  currentRound: null,      // Round number
  currentLobbyId: null,    // Active lobby
  currentLobbyMaxPlayers: null,
  connected: false,        // WebSocket connected?
  hasConnected: false,     // Ever connected this session?
  lobbies: [],             // Available lobbies
};
```

## Execution Flow

```mermaid
sequenceDiagram
    participant User as User
    participant App as app.js
    participant API as api.js
    participant WS as ws.js
    participant Input as inputs.js
    participant Render as render.js

    Note over App: Page load
    App->>App: Initialize DOM, UI, state
    App->>API: GET /api/runs/lobbies
    API-->>App: Lobby list
    App->>App: Render lobby selector
    App->>App: Start renderLoop (rAF)

    Note over User,Render: Authentication
    User->>App: Click Login
    App->>API: POST /api/auth/login
    API-->>App: {access_token, user}
    App->>App: Store token, update UI

    Note over User,Render: Game Connection
    User->>App: Click Play
    App->>API: POST /api/runs {lobby_id}
    API-->>App: {run_id, game_token, ws_path}
    App->>WS: connectWebSocket(url, run_id, token)
    WS->>WS: Open WebSocket, send HELLO

    WS-->>App: WELCOME message
    App->>App: Start inputLoop (setInterval, 20 Hz)

    loop Input Loop (20 Hz)
        App->>Input: computeMoveVector(pressedKeys)
        App->>Input: computeFirePressed(pressedKeys)
        App->>WS: Send INPUT {seq, move, fire}
    end

    loop Snapshot Reception
        WS-->>App: SNAPSHOT message
        App->>App: Update state.snapshot
        App->>App: Update leaderboard, round overlay
    end

    loop Render Loop (rAF ~60fps)
        App->>Render: renderFrame(canvas, ctx, state, config)
        Render->>Render: Clear canvas
        Render->>Render: Draw arena background
        Render->>Render: Draw players (circles + gun lines)
        Render->>Render: Draw projectiles
    end
```

## Input Processing

```mermaid
graph LR
    KD["keydown event"] --> PS["pressedKeys Set"]
    KU["keyup event"] --> PS
    PS --> MV["computeMoveVector()"]
    PS --> FP["computeFirePressed()"]
    MV --> INPUT["INPUT message"]
    FP --> INPUT
```

Key mappings:

| Keys | Direction |
|------|-----------|
| W / ArrowUp | y: -1 |
| S / ArrowDown | y: +1 |
| A / ArrowLeft | x: -1 |
| D / ArrowRight | x: +1 |
| Space | fire: true |

The move vector components are summed from pressed keys, giving values in `{-1, 0, 1}` per axis.

## No Build Step

The client uses plain ES module imports with `.js` extensions, served directly by nginx. No transpilation or bundling is required. JSDoc annotations provide type documentation without TypeScript compilation.
