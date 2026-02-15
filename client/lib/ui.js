/**
 * Build UI helper functions bound to DOM elements.
 * @param {Record<string, HTMLElement>} elements
 * @returns {{ setStatus: Function, setWsState: Function, setAuthInfo: Function, setRunId: Function, setTick: Function, setArenaHeaderVisible: Function, setActiveLobby: Function, setPlayerCount: Function, setAuthBusy: Function, setLobbyEnabled: Function, setLobbyOptions: Function, setPlayEnabled: Function, setDisconnectEnabled: Function, setPlayLabel: Function, setHistoryLoading: Function, setLeaderboard: Function, setScoreHistory: Function, setRoundOverlay: Function }}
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
   * Toggle the arena header visibility.
   * @param {boolean} visible
   */
  const setArenaHeaderVisible = (visible) => {
    elements.arenaHeader.hidden = !visible;
  };

  /**
   * Update the active lobby label shown above the arena.
   * @param {string} value
   */
  const setActiveLobby = (value) => {
    elements.activeLobby.textContent = value;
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
   * Toggle lobby selector enabled state.
   * @param {boolean} enabled
   */
  const setLobbyEnabled = (enabled) => {
    if (!(elements.lobbySelect instanceof HTMLSelectElement)) {
      return;
    }
    elements.lobbySelect.disabled = !enabled;
  };

  /**
   * Render lobby options in the selector.
   * @param {Array<{ lobby_id: string, label: string, max_players: number }>} lobbies
   * @param {string|null} selectedLobbyId
   */
  const setLobbyOptions = (lobbies, selectedLobbyId) => {
    if (!(elements.lobbySelect instanceof HTMLSelectElement)) {
      return;
    }
    elements.lobbySelect.innerHTML = "";
    for (const lobby of lobbies) {
      const option = document.createElement("option");
      option.value = lobby.lobby_id;
      option.textContent = `${lobby.label} (${lobby.max_players} max)`;
      if (selectedLobbyId && selectedLobbyId === lobby.lobby_id) {
        option.selected = true;
      }
      elements.lobbySelect.append(option);
    }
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

  /**
   * Render or hide round lifecycle overlay content.
   * @param {{ visible: boolean, title?: string, subtitle?: string, standings?: Array<{ rank: number, id: string, score: number }> }} overlay
   */
  const setRoundOverlay = (overlay) => {
    const isVisible = !!overlay.visible;
    elements.roundOverlay.hidden = !isVisible;
    if (!isVisible) {
      elements.roundOverlayTitle.textContent = "";
      elements.roundOverlaySubtitle.textContent = "";
      elements.roundOverlayStandings.innerHTML = "";
      return;
    }
    elements.roundOverlayTitle.textContent = overlay.title || "";
    elements.roundOverlaySubtitle.textContent = overlay.subtitle || "";
    const standings = Array.isArray(overlay.standings) ? overlay.standings : [];
    elements.roundOverlayStandings.innerHTML = standings
      .map(
        (entry) =>
          `<li class="overlay-row">` +
          `<span>#${entry.rank} ${entry.id}</span>` +
          `<span>${entry.score}</span>` +
          "</li>"
      )
      .join("");
  };

  return {
    setStatus,
    setWsState,
    setAuthInfo,
    setRunId,
    setTick,
    setArenaHeaderVisible,
    setActiveLobby,
    setPlayerCount,
    setAuthBusy,
    setLobbyEnabled,
    setLobbyOptions,
    setPlayEnabled,
    setDisconnectEnabled,
    setPlayLabel,
    setHistoryLoading,
    setLeaderboard,
    setScoreHistory,
    setRoundOverlay,
  };
};
