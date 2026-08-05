# Features

## Lobbies

Arena Fighter offers three lobbies with different sizes and bot difficulties:

| Lobby | Max Players | Bot Count | Bot Difficulty |
|-------|-------------|-----------|----------------|
| **Lobby 1** (Duel Grounds) | 4 | 1 | Easy |
| **Lobby 2** (Skirmish) | 8 | 2 | Medium |
| **Lobby 3** (Mayhem) | 12 | 3 | Hard |

Select an arena card before clicking **Enter arena**.

## Soundtrack

Use the **Soundtrack** control in any screen header to start or stop the ambient
arena score. Music is off by default and begins only after you select the control.
It continues when moving between screens, becoming more rhythmic as you enter the
lobby and match, and automatically pauses in a hidden tab.

## Controls

| Key | Action |
|-----|--------|
| W / Arrow Up | Move up |
| S / Arrow Down | Move down |
| A / Arrow Left | Move left |
| D / Arrow Right | Move right |
| Space | Fire |

Movement keys can be combined for diagonal movement. The gun rotates automatically.

## Bot AI

Bots are AI-controlled players that behave differently based on difficulty:

- **Easy**: Slow movement, inaccurate shooting, keeps distance
- **Medium**: Moderate speed and accuracy, balanced positioning
- **Hard**: Fast, accurate, aggressive pursuit

Bots target the nearest player (human or bot) and fire when aligned within a 10-degree tolerance. If a human player joins a full lobby, a bot is automatically evicted to make room.

## Round System

Games are played in **60-second rounds**:

1. **Waiting** — No round active. Starts when a player joins.
2. **Active** — 60-second timed round. Players move, shoot, and score.
3. **Round End** — 3-second results screen showing top 5 players.
4. **Countdown** — 10-second countdown before the next round.

After countdown, all players respawn and scores reset to 0.

## Scoring

- **Hit another player**: Shooter gets +1, target gets -1
- **Hit yourself**: You get -1 (no +1 bonus)
- Scores reset at the start of each new round

## Leaderboard

The in-game leaderboard shows the top 5 players by score, updated in real-time. If you're not in the top 5, your position is shown separately.

## Score History

After playing rounds, use **Refresh archive** in the lobby to load your saved
round-end scores from the backend.

## Projectile Physics

- Projectiles travel at 800 units/second
- Projectiles **bounce off arena walls** (they don't despawn at edges)
- Projectiles despawn after 5 seconds (lifetime limit)
- Projectiles despawn on hitting any player
- Projectiles spawn from the gun tip, not the player center
