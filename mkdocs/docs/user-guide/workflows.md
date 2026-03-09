# Workflows

## Register and Login

1. Open `http://localhost:8080` in your browser
2. Enter an email and password in the auth form
3. Click **Register** (first time) or **Login** (returning)
4. You should see "Authenticated. Ready to create a run."

## Play a Game

1. **Select a lobby** from the dropdown (default: Lobby 1)
2. Click **Create Run + Connect**
3. Wait for "Handshake complete. Streaming snapshots."
4. **Move** with WASD or arrow keys
5. **Shoot** with Space
6. Watch the leaderboard update in real-time

## View Round Results

At the end of each 60-second round:

1. The **Round End** overlay shows top 5 standings for 3 seconds
2. A **Countdown** overlay shows the timer before the next round
3. When the countdown ends, you respawn and a new round begins

## View Score History

1. After playing at least one full round, click **Load Previous Scores**
2. Your top saved scores appear below the game area
3. Scores are saved automatically at the end of each round

## Reconnect

If your connection drops:

1. The status will show "WebSocket closed"
2. Click **Reconnect** to rejoin the same lobby
3. Your player state (position, score) persists if you reconnect before the room resets

## Disconnect

Click the **Disconnect** button to cleanly close your WebSocket connection. You can reconnect at any time by clicking the play button again.
