/**
 * Build UI helper functions bound to DOM elements.
 * @param {Record<string, HTMLElement>} elements
 * @returns {{ setStatus: Function, setWsState: Function, setAuthInfo: Function, setRunId: Function, setTick: Function, setPlayerCount: Function, setAuthBusy: Function, setPlayEnabled: Function, setDisconnectEnabled: Function, setPlayLabel: Function, setHistoryLoading: Function, setLeaderboard: Function, setScoreHistory: Function }}
 */
export const createUi = (elements) => {
  /**
   * Update status text and tone.
   * @param {string} message
   * @param {string} tone
   */
  const setStatus = (message, tone = "neutral") => {
    elements.status.textContent = message;
    elements.status.dataset.tone = tone;
  };

  /**
   * Update websocket status pill text and state.
   * @param {string} state
   * @param {string} message
   */
  const setWsState = (state, message) => {
    elements.wsState.textContent = message;
    elements.wsState.dataset.state = state;
  };

  /**
   * Update the auth info label.
   * @param {string} message
   */
  const setAuthInfo = (message) => {
    elements.authInfo.textContent = message;
  };

  /**
   * Update the run id label.
   * @param {string} message
   */
  const setRunId = (message) => {
    elements.runId.textContent = message;
  };

  /**
   * Update the tick label.
   * @param {number|string} value
   */
  const setTick = (value) => {
    elements.tick.textContent = value;
  };

  /**
   * Update the player count label.
   * @param {number|string} value
   */
  const setPlayerCount = (value) => {
    elements.playerCount.textContent = value;
  };

  /**
   * Toggle auth button disabled state.
   * @param {boolean} isBusy
   */
  const setAuthBusy = (isBusy) => {
    elements.registerBtn.disabled = isBusy;
    elements.loginBtn.disabled = isBusy;
  };

  /**
   * Toggle play button enabled state.
   * @param {boolean} enabled
   */
  const setPlayEnabled = (enabled) => {
    elements.playBtn.disabled = !enabled;
  };

  /**
   * Toggle disconnect button enabled state.
   * @param {boolean} enabled
   */
  const setDisconnectEnabled = (enabled) => {
    elements.disconnectBtn.disabled = !enabled;
  };

  /**
   * Update the play button label.
   * @param {string} message
   */
  const setPlayLabel = (message) => {
    elements.playBtn.textContent = message;
  };

  /**
   * Toggle score-history loading button state.
   * @param {boolean} isLoading
   */
  const setHistoryLoading = (isLoading) => {
    if (!(elements.loadScoresBtn instanceof HTMLButtonElement)) {
      return;
    }
    elements.loadScoresBtn.disabled = isLoading;
    elements.loadScoresBtn.textContent = isLoading
      ? "Loading history..."
      : "Load Top 5 Scores";
  };

  /**
   * Render live leaderboard rows.
   * @param {Array<{ rank: number, id: string, score: number, isYou: boolean }>} rows
   */
  const setLeaderboard = (rows) => {
    if (!elements.leaderboardList) {
      return;
    }
    if (!Array.isArray(rows) || rows.length === 0) {
      elements.leaderboardList.innerHTML =
        '<li class="list-empty">Waiting for players...</li>';
      return;
    }

    elements.leaderboardList.innerHTML = rows
      .map(
        (row) =>
          `<li class="score-row${row.isYou ? " score-row-you" : ""}">` +
          `<span>#${row.rank} ${row.isYou ? "You" : row.id}</span>` +
          `<span>${row.score}</span>` +
          "</li>"
      )
      .join("");
  };

  /**
   * Render score history entries.
   * @param {Array<{ run_id: string, score: number, recorded_at: string }>} entries
   */
  const setScoreHistory = (entries) => {
    if (!elements.scoreHistoryList) {
      return;
    }
    const limitedEntries = Array.isArray(entries) ? entries.slice(0, 5) : [];
    if (limitedEntries.length === 0) {
      elements.scoreHistoryList.innerHTML =
        '<li class="list-empty">No saved scores yet.</li>';
      return;
    }

    elements.scoreHistoryList.innerHTML = limitedEntries
      .map((entry) => {
        const recordedAt = new Date(entry.recorded_at).toLocaleString();
        return (
          '<li class="history-row">' +
          `<span>${recordedAt}</span>` +
          `<span class="history-run" title="${entry.run_id}">${entry.run_id}</span>` +
          `<span>${entry.score}</span>` +
          "</li>"
        );
      })
      .join("");
  };

  return {
    setStatus,
    setWsState,
    setAuthInfo,
    setRunId,
    setTick,
    setPlayerCount,
    setAuthBusy,
    setPlayEnabled,
    setDisconnectEnabled,
    setPlayLabel,
    setHistoryLoading,
    setLeaderboard,
    setScoreHistory,
  };
};
