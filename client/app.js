import { getJson, postJson } from "./lib/api.js";
import { MESSAGE_TYPES } from "./lib/constants.js";
import { CONFIG } from "./lib/config.js";
import { applyCombatRenderConfig } from "./lib/combatRenderConfig.js";
import { initDom } from "./lib/dom.js";
import { computeFirePressed, computeMoveVector } from "./lib/inputs.js";
import { shouldPreventGameplayScroll } from "./lib/keyboard.js";
import { buildLeaderboardRows, compactPlayerLabel } from "./lib/leaderboard.js";
import { renderFrame, resizeCanvas } from "./lib/render.js";
import { formatElapsedTime, resolveSnapshotElapsedSeconds } from "./lib/time.js";
import {
  connectWebSocket,
  logWs,
  resolveWebSocketUrl,
  sanitizePacket,
} from "./lib/ws.js";
import { createUi } from "./lib/ui.js";

/** @typedef {import("./lib/types.js").RunResponse} RunResponse */
/** @typedef {import("./lib/types.js").ServerMessage} ServerMessage */

const { elements, ctx } = initDom();
const ui = createUi(elements);
const initialPlayLabel = elements.playBtn.textContent || "Create Run + Connect";

const state = {
  accessToken: null,
  user: null,
  ws: null,
  runId: null,
  gameToken: null,
  inputSeq: 0,
  inputTimer: null,
  snapshot: null,
  tickHz: 60,
  snapshotHz: 20,
  arenaSize: CONFIG.arenaSize,
  renderConfig: { ...CONFIG },
  currentPlayerId: null,
  currentRound: null,
  connected: false,
  hasConnected: false,
};
const HISTORY_LIMIT = 5;

const pressedKeys = new Set();

const clearPressedKeys = () => {
  pressedKeys.clear();
};

/**
 * Return true when the event target is a text-editing control.
 * @param {EventTarget|null} target
 * @returns {boolean}
 */
const isTextInputTarget = (target) => {
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  if (target.isContentEditable) {
    return true;
  }
  return (
    target instanceof HTMLInputElement ||
    target instanceof HTMLTextAreaElement ||
    target instanceof HTMLSelectElement
  );
};

/**
 * Prevent browser page scrolling for gameplay keys when not typing in inputs.
 * @param {KeyboardEvent} event
 */
const preventScrollForGameplayKeys = (event) => {
  if (
    shouldPreventGameplayScroll({
      code: event.code,
      key: event.key,
      altKey: event.altKey,
      ctrlKey: event.ctrlKey,
      metaKey: event.metaKey,
      isEditingTarget: isTextInputTarget(event.target),
    })
  ) {
    event.preventDefault();
  }
};

/**
 * Recompute and render leaderboard rows using latest snapshot state.
 */
const updateLeaderboard = () => {
  const rows = buildLeaderboardRows(
    state.snapshot?.players,
    state.currentPlayerId
  ).map((row) => ({
    ...row,
    id: compactPlayerLabel(row.id),
  }));
  ui.setLeaderboard(rows);
};

/**
 * Read the email/password fields from the auth form.
 * @returns {{ email: string, password: string }}
 */
const readCredentials = () => ({
  email: elements.email.value.trim(),
  password: elements.password.value,
});

/**
 * Reset connection-related UI and state.
 * @param {{ statusMessage: string, statusTone: string, wsState: string, wsLabel: string }} params
 */
const resetConnectionState = ({
  statusMessage,
  statusTone,
  wsState,
  wsLabel,
}) => {
  clearPressedKeys();
  ui.setWsState(wsState, wsLabel);
  ui.setStatus(statusMessage, statusTone);
  state.connected = false;
  state.ws = null;
  state.snapshot = null;
  state.currentPlayerId = null;
  state.currentRound = null;
  ui.setPlayEnabled(!!state.accessToken);
  ui.setPlayLabel(state.hasConnected ? "Reconnect" : initialPlayLabel);
  ui.setDisconnectEnabled(false);
  ui.setLeaderboard([]);
  stopInputLoop();
};

/**
 * Authenticate the user via register or login.
 * @param {string} endpoint
 */
const handleAuth = async (endpoint) => {
  const credentials = readCredentials();
  if (!credentials.email || !credentials.password) {
    ui.setStatus("Enter both email and password.", "warning");
    return;
  }

  try {
    ui.setAuthBusy(true);
    ui.setStatus("Authenticating...", "info");
    const data = await postJson(`/api/auth/${endpoint}`, credentials);
    state.accessToken = data.access_token;
    state.user = data.user;
    ui.setAuthInfo(`Logged in as ${data.user.email}`);
    ui.setPlayEnabled(true);
    ui.setDisconnectEnabled(false);
    ui.setPlayLabel(initialPlayLabel);
    ui.setScoreHistory([]);
    ui.setStatus("Authenticated. Ready to create a run.", "success");
  } catch (err) {
    ui.setStatus(err.message, "error");
  } finally {
    ui.setAuthBusy(false);
  }
};

/**
 * Handle websocket close cleanup.
 */
const handleSocketClose = () => {
  resetConnectionState({
    statusMessage: "WebSocket closed.",
    statusTone: "warning",
    wsState: "offline",
    wsLabel: "Disconnected",
  });
};

/**
 * Handle websocket error cleanup.
 */
const handleSocketError = () => {
  resetConnectionState({
    statusMessage: "WebSocket error.",
    statusTone: "error",
    wsState: "error",
    wsLabel: "Error",
  });
};

/**
 * Handle websocket messages from the server.
 * @param {ServerMessage} message
 */
const handleMessage = (message) => {
  if (message.type === MESSAGE_TYPES.WELCOME) {
    state.tickHz = message.tick_hz;
    state.snapshotHz = message.snapshot_hz;
    state.currentPlayerId = message.your_id;
    state.renderConfig = applyCombatRenderConfig(state.renderConfig, message.combat);
    state.currentRound = null;
    ui.setWsState("live", "Live");
    ui.setStatus("Handshake complete. Streaming snapshots.", "success");
    state.connected = true;
    state.hasConnected = true;
    ui.setPlayEnabled(false);
    ui.setPlayLabel("Reconnect");
    ui.setDisconnectEnabled(true);
    startInputLoop();
    return;
  }

  if (message.type === MESSAGE_TYPES.SNAPSHOT) {
    if (Number.isInteger(message.round)) {
      if (state.currentRound !== null && message.round > state.currentRound) {
        ui.setStatus(
          `Round ${state.currentRound} ended. Scores saved. Round ${message.round} started.`,
          "info"
        );
      }
      state.currentRound = message.round;
    }
    state.renderConfig = applyCombatRenderConfig(state.renderConfig, message.combat);
    state.snapshot = message;
    const elapsedSeconds = resolveSnapshotElapsedSeconds(message, state.tickHz);
    ui.setTick(formatElapsedTime(elapsedSeconds));
    ui.setPlayerCount(message.players ? message.players.length : 0);
    updateLeaderboard();
  }
};

/**
 * Surface JSON parse errors from the websocket.
 * @param {unknown} err
 */
const handleParseError = (err) => {
  ui.setStatus("Received a malformed message from the server.", "warning");
  if (CONFIG.wsLogging) {
    console.warn("WebSocket parse error:", err);
  }
};

/**
 * Open a websocket connection and register handlers.
 * @param {string} wsUrl
 * @param {string} runId
 * @param {string} gameToken
 */
const openWebSocket = (wsUrl, runId, gameToken) => {
  if (state.ws) {
    state.ws.close();
  }

  ui.setWsState("connecting", "Connecting");
  ui.setPlayLabel("Connecting...");
  ui.setDisconnectEnabled(true);

  state.ws = connectWebSocket({
    wsUrl,
    runId,
    gameToken,
    config: CONFIG,
    onOpen: () => {
      ui.setStatus("WebSocket connected. Sending handshake...", "info");
    },
    onMessage: handleMessage,
    onClose: handleSocketClose,
    onError: handleSocketError,
    onParseError: handleParseError,
  });
};

/**
 * Create a run and then connect to the game server.
 */
const createRun = async () => {
  if (!state.accessToken) {
    ui.setStatus("Login first so we can create a run.", "warning");
    return;
  }

  try {
    ui.setPlayEnabled(false);
    ui.setPlayLabel("Creating run...");
    ui.setStatus("Requesting a run...", "info");
    const data = /** @type {RunResponse} */ (
      await postJson("/api/runs", {}, state.accessToken)
    );
    state.runId = data.run_id;
    state.gameToken = data.game_token;
    ui.setRunId(data.run_id);
    const wsUrl = resolveWebSocketUrl(data.ws_path || data.ws_url);
    openWebSocket(wsUrl, data.run_id, data.game_token);
  } catch (err) {
    ui.setStatus(err.message, "error");
    ui.setPlayEnabled(true);
    ui.setPlayLabel(initialPlayLabel);
  }
};

/**
 * Request and render the authenticated player's saved score history.
 */
const loadScoreHistory = async () => {
  if (!state.accessToken) {
    ui.setStatus("Login first to view top scores.", "warning");
    return;
  }
  try {
    ui.setHistoryLoading(true);
    const data = await getJson(
      `/api/scores/history?limit=${HISTORY_LIMIT}`,
      state.accessToken
    );
    ui.setScoreHistory(data.scores || []);
    resizeCanvas(elements.canvas, ctx);
    ui.setStatus("Loaded top scores.", "info");
  } catch (err) {
    ui.setStatus(err.message, "error");
  } finally {
    ui.setHistoryLoading(false);
  }
};

/**
 * Begin sending inputs at a fixed cadence.
 */
const startInputLoop = () => {
  stopInputLoop();
  const interval = 1000 / CONFIG.inputHz;
  state.inputTimer = window.setInterval(sendInput, interval);
};

/**
 * Stop the input sending timer.
 */
const stopInputLoop = () => {
  if (state.inputTimer) {
    window.clearInterval(state.inputTimer);
    state.inputTimer = null;
  }
};

/**
 * Send the latest input snapshot to the game server.
 */
const sendInput = () => {
  if (!state.ws || state.ws.readyState !== WebSocket.OPEN) {
    return;
  }
  const move = computeMoveVector(pressedKeys);
  const fire = computeFirePressed(pressedKeys);
  state.inputSeq += 1;
  const payload = {
    type: MESSAGE_TYPES.INPUT,
    seq: state.inputSeq,
    move,
    fire,
  };
  logWs("send", sanitizePacket(payload), CONFIG);
  state.ws.send(JSON.stringify(payload));
};

/**
 * Render frames using requestAnimationFrame.
 */
const renderLoop = () => {
  renderFrame(elements.canvas, ctx, state, state.renderConfig);
  requestAnimationFrame(renderLoop);
};

window.addEventListener("resize", () => {
  resizeCanvas(elements.canvas, ctx);
});

if (typeof ResizeObserver !== "undefined") {
  const canvasResizeObserver = new ResizeObserver(() => {
    resizeCanvas(elements.canvas, ctx);
  });
  canvasResizeObserver.observe(elements.canvas);
}

window.addEventListener(
  "keydown",
  (event) => {
    preventScrollForGameplayKeys(event);
    pressedKeys.add(event.code);
  },
  { capture: true }
);

window.addEventListener(
  "keyup",
  (event) => {
    preventScrollForGameplayKeys(event);
    pressedKeys.delete(event.code);
  },
  { capture: true }
);

window.addEventListener(
  "keypress",
  (event) => {
    preventScrollForGameplayKeys(event);
  },
  { capture: true }
);

window.addEventListener("blur", () => {
  clearPressedKeys();
});

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "hidden") {
    clearPressedKeys();
  }
});

elements.registerBtn.addEventListener("click", () => handleAuth("register"));
elements.authForm.addEventListener("submit", (event) => {
  event.preventDefault();
  handleAuth("login");
});
elements.playBtn.addEventListener("click", () => createRun());
if (elements.loadScoresBtn) {
  elements.loadScoresBtn.addEventListener("click", () => loadScoreHistory());
}
elements.disconnectBtn.addEventListener("click", () => {
  if (state.ws) {
    ui.setStatus("Disconnecting...", "warning");
    ui.setPlayEnabled(false);
    ui.setDisconnectEnabled(false);
    state.ws.close(1000, "Client disconnect");
  }
});

ui.setStatus("Ready to authenticate.", "neutral");
ui.setWsState("offline", "Disconnected");
ui.setDisconnectEnabled(false);
ui.setHistoryLoading(false);
ui.setLeaderboard([]);
ui.setScoreHistory([]);
resizeCanvas(elements.canvas, ctx);
renderLoop();
