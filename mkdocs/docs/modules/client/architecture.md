# Client Architecture

## Module Map

```mermaid
graph TB
    App["App.tsx<br/>Screen orchestration"]
    Screens["screens/<br/>React product UI"]
    API["api/client.ts<br/>Typed HTTP boundary"]
    Schema["protocol/schemas.ts<br/>Zod validation"]
    Session["GameSession<br/>WebSocket lifecycle"]
    Input["InputController<br/>30 Hz intent"]
    Store["GameStore<br/>immutable snapshots"]
    HUD["MatchScreen<br/>React subscription"]
    Canvas["ArenaCanvas<br/>rAF loop"]
    Renderer["renderer.ts<br/>Canvas 2D"]
    Music["ArenaMusic<br/>procedural Web Audio"]

    App --> Screens
    App --> API
    API --> Schema
    App --> Session
    App --> Music
    Session --> Schema
    Session --> Input
    Session --> Store
    Store --> HUD
    Store --> Canvas
    Canvas --> Renderer
```

## State and Frame Separation

React owns navigation, request state, accessibility, and HUD composition.
`GameStore` is an external immutable store subscribed to through
`useSyncExternalStore`, so incoming authoritative snapshots update the interface
without placing socket state in the DOM.

The Canvas render loop does not wait for React. On every animation frame it reads
the latest two snapshots from `GameStore`, calculates an interpolation alpha from
the server snapshot rate, and draws a visual midpoint. This smooths 20 Hz network
updates on a 60+ Hz display without introducing client-authoritative simulation.

## Execution Flow

```mermaid
sequenceDiagram
    participant User
    participant App
    participant API
    participant Session as GameSession
    participant Server as Game server
    participant Store as GameStore
    participant Canvas

    User->>App: Register or login
    App->>API: POST auth request
    API-->>App: validated access token + user
    User->>App: Select lobby and enter
    App->>API: POST /api/runs
    API-->>App: validated run + short-lived token
    App->>Session: connect(run)
    Session->>Server: WebSocket + HELLO
    Server-->>Session: WELCOME
    Session->>Session: start 30 Hz input controller
    loop authoritative snapshots
        Server-->>Session: SNAPSHOT
        Session->>Store: validate and publish
        Store-->>App: update HUD subscribers
        Store-->>Canvas: read during next animation frame
    end
```

## Lifecycle Rules

- `GameSession` owns exactly one current socket and ignores events from stale ones.
- Blur and hidden-tab events clear held keys to prevent stuck movement/fire.
- Leaving a match closes the socket, stops input, and resets the external store.
- Access tokens are not persisted to browser storage.
- Malformed external messages become visible connection/API errors.
- Music starts only through the soundtrack control, suspends when the page is
  hidden, persists across screen transitions, and disposes its `AudioContext` on
  stop or application unmount.

## Procedural Soundtrack

`ArenaMusic` uses a short look-ahead scheduler to arrange an original 92 BPM,
eight-bar score on a true sixteenth-note grid. Evolving pads, a composed lead phrase,
warm bass, arpeggios, kick, snare, hats, transitions, and filtered texture feed a
signal path with tone shaping, compression, dotted delay, and a generated stereo
reverb impulse. No music file or third-party audio service is loaded at runtime.

Ambient, rhythm, and lead buses have separate scene mixes. `App` passes the current
welcome, lobby, or match scene through `useArenaMusic`; the engine crossfades the
layer gains without interrupting the arrangement or creating a second audio context.
