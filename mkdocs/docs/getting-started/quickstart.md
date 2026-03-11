# Quickstart

This guide walks you through playing your first game.

## 1. Start the Stack

```bash
docker compose up --build
```

Wait until all services are healthy (backend, game_server, nginx, postgres).

## 2. Open the Game

Navigate to `http://localhost:8080` in your browser.

## 3. Register

1. Enter an email address and password
2. Click **Register**
3. You should see: "Authenticated. Ready to create a run."

## 4. Select a Lobby

Choose from the lobby dropdown:

- **Lobby 1 (Duel Grounds)** — 4 max players, 1 easy bot
- **Lobby 2 (Skirmish)** — 8 max players, 2 medium bots
- **Lobby 3 (Mayhem)** — 12 max players, 3 hard bots

## 5. Play

1. Click **Create Run + Connect**
2. Wait for "Handshake complete. Streaming snapshots."
3. Use **WASD** or **arrow keys** to move
4. Press **Space** to fire
5. Watch the leaderboard in the top-right corner

## 6. Round Cycle

- Each round lasts **60 seconds**
- After the round ends, a **3-second results screen** shows top players
- A **10-second countdown** precedes the next round
- Scores reset at the start of each new round

## 7. View Score History

After completing at least one round, click **Load Previous Scores** to see your saved scores.

## What's Happening Under the Hood

```mermaid
sequenceDiagram
    participant You as Your Browser
    participant N as Nginx :8080
    participant B as Backend
    participant G as Game Server

    You->>N: POST /api/auth/register
    N->>B: proxy
    B-->>You: {access_token}

    You->>N: POST /api/runs {lobby_id}
    N->>B: proxy
    B-->>You: {run_id, game_token}

    You->>N: WS /ws
    N->>G: WS upgrade
    You->>G: HELLO {run_id, token}
    G-->>You: WELCOME + SNAPSHOT

    loop Gameplay
        You->>G: INPUT (20 Hz)
        G-->>You: SNAPSHOT (20 Hz)
    end
```
