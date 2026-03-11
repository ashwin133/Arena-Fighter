# Client Services

## ws.js — WebSocket Client

### `connectWebSocket(options)`

Opens a WebSocket connection and sends the HELLO handshake.

**Options**:

| Param | Type | Description |
|-------|------|-------------|
| `wsUrl` | string | Full WebSocket URL |
| `runId` | string | Lobby/run ID |
| `gameToken` | string | Short-lived JWT |
| `config` | object | Client configuration |
| `onOpen` | function | Called on connection open |
| `onMessage` | function | Called with parsed server messages |
| `onClose` | function | Called on connection close |
| `onError` | function | Called on error |
| `onParseError` | function | Called on JSON parse failure |

### `resolveWebSocketUrl(path)`

Builds a full `ws://` or `wss://` URL from a relative path using the current page's host and protocol.

### `sanitizePacket(payload)`

Strips verbose fields for debug logging.

## api.js — HTTP Helpers

### `getJson(path, token?)`

Sends a GET request with optional Bearer token. Returns parsed JSON.

### `postJson(path, body, token?)`

Sends a POST request with JSON body and optional Bearer token. Returns parsed JSON.

Both functions throw on non-OK responses with the error message from the response body.

## inputs.js — Input Processing

### `computeMoveVector(pressedKeys)`

Returns `{x, y}` movement intent from the current set of pressed keys.

| Key(s) | Result |
|--------|--------|
| W / ArrowUp | `y: -1` |
| S / ArrowDown | `y: +1` |
| A / ArrowLeft | `x: -1` |
| D / ArrowRight | `x: +1` |
| Multiple | Summed (e.g., W+D = `{x:1, y:-1}`) |

### `computeFirePressed(pressedKeys)`

Returns `true` if the Space key is currently pressed.

## render.js — Canvas Rendering

### `renderFrame(canvas, ctx, state, config)`

Main render function called on each `requestAnimationFrame`. Draws:

1. Arena background (scaled to canvas)
2. Player circles with team colors
3. Gun barrel lines on each player
4. Projectile circles
5. Player ID labels

### `resizeCanvas(canvas, ctx)`

Adjusts canvas dimensions to match its CSS container size, maintaining correct pixel ratio.

## ui.js — DOM Facade

`createUi(elements)` returns an object with setter methods:

| Method | Purpose |
|--------|---------|
| `setStatus(msg, tone)` | Update status bar text and color |
| `setWsState(state, label)` | Update WebSocket indicator |
| `setPlayEnabled(bool)` | Enable/disable play button |
| `setPlayLabel(text)` | Update play button text |
| `setDisconnectEnabled(bool)` | Enable/disable disconnect button |
| `setAuthBusy(bool)` | Toggle auth form busy state |
| `setAuthInfo(text)` | Show logged-in user info |
| `setRunId(id)` | Display current run ID |
| `setTick(text)` | Display elapsed time |
| `setLeaderboard(rows)` | Render leaderboard entries |
| `setRoundOverlay(overlay)` | Show/hide round phase overlay |
| `setLobbyOptions(lobbies, selected)` | Populate lobby selector |
| `setLobbyEnabled(bool)` | Enable/disable lobby selector |
| `setScoreHistory(scores)` | Render score history table |
| `setHistoryLoading(bool)` | Toggle history loading state |
| `setActiveLobby(text)` | Update arena header lobby label |
| `setPlayerCount(count)` | Update player count display |
| `setArenaHeaderVisible(bool)` | Show/hide arena header |

## leaderboard.js — Score Display

### `buildLeaderboardRows(players, currentPlayerId)`

Sorts players by score (descending), returns top 5 plus the current player if not in top 5.

### `compactPlayerLabel(id)`

Shortens player IDs for display (e.g., `"bot-1"` stays as-is, UUIDs are truncated).

## roundPhase.js — Phase Overlays

### `buildRoundOverlay(snapshot, currentPlayerId)`

Returns an overlay descriptor based on the snapshot's `phase`:

| Phase | Overlay |
|-------|---------|
| `active` | Hidden |
| `round_end` | "Round Complete" + top 5 standings |
| `countdown` | Countdown timer + standings |
| `waiting` | "Waiting for players" |
