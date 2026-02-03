/**
 * Build UI helper functions bound to DOM elements.
 * @param {Record<string, HTMLElement>} elements
 * @returns {{ setStatus: Function, setWsState: Function, setAuthInfo: Function, setRunId: Function, setTick: Function, setPlayerCount: Function, setAuthBusy: Function, setPlayEnabled: Function, setDisconnectEnabled: Function, setPlayLabel: Function }}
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
  };
};
