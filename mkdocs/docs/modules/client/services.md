# Client Services

## Typed API Client

`src/api/client.ts` exposes authentication, lobby discovery, run creation, and
score-history calls. It attaches bearer tokens where required, parses useful error
messages, and validates successful JSON responses before returning typed values.

## GameSession

`GameSession.connect(run)` resolves the relative WebSocket path against the current
host, opens a single owned connection, sends HELLO, validates all server messages,
and starts input transmission only after WELCOME. `disconnect()` stops listeners,
clears input, closes the active socket, and resets game state.

## InputController

The controller tracks WASD/arrow keys and Space. It computes normalized movement,
increments a sequence number, and sends intent at 30 Hz. Gameplay keys prevent page
scrolling only while the controller is active. Blur and visibility changes clear
the pressed-key set.

## GameStore

The store publishes stable immutable state for React and retains the previous and
current snapshots for the renderer. Its render view includes an interpolation alpha
based on the WELCOME snapshot frequency and the most recent receive timestamp.

## Canvas Renderer

The renderer sizes its backing buffer for device pixel ratio, fits server arena
coordinates into the available viewport, and draws the grid, scan treatment,
players, gun direction, labels, and velocity-oriented projectile trails. Combat
dimensions come from server WELCOME/SNAPSHOT data.

## ArenaMusic

The soundtrack engine schedules an eight-bar neon-arena arrangement through the Web
Audio API. A single app-level `useArenaMusic` hook keeps playback alive and asks the
engine to crossfade its ambient, rhythm, and lead buses as the UI moves through
welcome, lobby, and match scenes. Playback is opt-in, suspends when the tab is
hidden, fades out on stop, and closes the audio context during cleanup.

## Pure Domain Helpers

- `domain/inputs.ts` — normalized input computation and gameplay-key guards
- `domain/leaderboard.ts` — top-five plus current-player ranking
- `domain/presentation.ts` — elapsed time and round-overlay descriptors
