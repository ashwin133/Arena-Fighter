# Workflows

## Register and Login

1. Open `http://localhost:8080` in your browser
2. Enter an email and access phrase
3. Click **Create pilot identity** (first time) or **Continue** (returning)
4. The lobby terminal opens after authentication

## Play Music

1. Find **Soundtrack · Off** in the current screen header
2. Select it to start the procedural score
3. Select **Soundtrack · On** at any time to stop it

## Play a Game

1. **Select an arena card** (default: Duel Grounds)
2. Click **Enter arena**
3. Wait for the connection badge to show **Live**
4. **Move** with WASD or arrow keys
5. **Shoot** with Space
6. Watch the leaderboard update in real-time

## View Round Results

At the end of each 60-second round:

1. The **Round End** overlay shows top 5 standings for 3 seconds
2. A **Countdown** overlay shows the timer before the next round
3. When the countdown ends, you respawn and a new round begins

## View Score History

1. After playing at least one full round, click **Refresh archive** in the lobby
2. Your top saved scores appear in the personal archive
3. Scores are saved automatically at the end of each round

## Reconnect

If your connection drops:

1. The connection overlay reports the interruption
2. Click **Reconnect** to rejoin the same lobby
3. Your player state (position, score) persists if you reconnect before the room resets

## Disconnect

Click **Leave arena** to cleanly close your WebSocket connection and return to the
lobby terminal. You can deploy again at any time.
