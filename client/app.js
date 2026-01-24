import { computeMoveVector } from "./lib/inputs.js";

const CONFIG = {
  inputHz: 30,
  arenaSize: 2000,
  gridStep: 100,
  playerRadius: 7,
  playerRadiusSelf: 10,
  wsLogging: true,
};

const getElement = (id) => {
  const element = document.getElementById(id);
  if (!element) {
    throw new Error(`Missing element: #${id}`);
  }
  return element;
};

const elements = {
  status: getElement("status"),
  authInfo: getElement("authInfo"),
  runId: getElement("runId"),
  wsState: getElement("wsState"),
  tick: getElement("tickValue"),
  playerCount: getElement("playerCount"),
  email: getElement("email"),
  password: getElement("password"),
  authForm: getElement("authForm"),
  registerBtn: getElement("registerBtn"),
  loginBtn: getElement("loginBtn"),
  playBtn: getElement("playBtn"),
  disconnectBtn: getElement("disconnectBtn"),
  canvas: getElement("arena"),
};

if (!(elements.canvas instanceof HTMLCanvasElement)) {
  throw new Error("Arena canvas is missing or invalid.");
}

const ctx = elements.canvas.getContext("2d");
if (!ctx) {
  throw new Error("Canvas 2D context is unavailable.");
}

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
  connected: false,
  hasConnected: false,
};

const pressedKeys = new Set();

function setStatus(message, tone = "neutral") {
  elements.status.textContent = message;
  elements.status.dataset.tone = tone;
}

function setWsState(state, message) {
  elements.wsState.textContent = message;
  elements.wsState.dataset.state = state;
}

function setAuthInfo(message) {
  elements.authInfo.textContent = message;
}

function setRunId(message) {
  elements.runId.textContent = message;
}

function setTick(value) {
  elements.tick.textContent = value;
}

function setPlayerCount(value) {
  elements.playerCount.textContent = value;
}

function logWs(direction, payload) {
  if (!CONFIG.wsLogging) {
    return;
  }
  console.log(`[WS ${direction}]`, payload);
}

function sanitizePacket(packet) {
  if (!packet || typeof packet !== "object") {
    return packet;
  }
  if (packet.type === "hello") {
    return { type: packet.type, run_id: packet.run_id };
  }
  if (packet.type === "input") {
    return { type: packet.type, seq: packet.seq, move: packet.move };
  }
  if (packet.type === "snapshot") {
    return {
      type: packet.type,
      tick: packet.tick,
      players: packet.players ? packet.players.length : 0,
    };
  }
  return packet;
}

function setAuthBusy(isBusy) {
  elements.registerBtn.disabled = isBusy;
  elements.loginBtn.disabled = isBusy;
}

function setPlayEnabled(enabled) {
  elements.playBtn.disabled = !enabled;
}

function setDisconnectEnabled(enabled) {
  elements.disconnectBtn.disabled = !enabled;
}

function setPlayLabel(message) {
  elements.playBtn.textContent = message;
}

function readCredentials() {
  return {
    email: elements.email.value.trim(),
    password: elements.password.value,
  };
}

async function postJson(path, payload, token) {
  const headers = { "Content-Type": "application/json" };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(path, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });
  const text = await response.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (err) {
      throw new Error("Received an invalid response from the server.");
    }
  }
  if (!response.ok) {
    throw new Error(data.detail || "Request failed.");
  }
  return data;
}

async function handleAuth(endpoint) {
  const credentials = readCredentials();
  if (!credentials.email || !credentials.password) {
    setStatus("Enter both email and password.", "warning");
    return;
  }

  try {
    setAuthBusy(true);
    setStatus("Authenticating...", "info");
    const data = await postJson(`/api/auth/${endpoint}`, credentials);
    state.accessToken = data.access_token;
    state.user = data.user;
    setAuthInfo(`Logged in as ${data.user.email}`);
    setPlayEnabled(true);
    setDisconnectEnabled(false);
    setStatus("Authenticated. Ready to create a run.", "success");
  } catch (err) {
    setStatus(err.message, "error");
  } finally {
    setAuthBusy(false);
  }
}

async function createRun() {
  if (!state.accessToken) {
    setStatus("Login first so we can create a run.", "warning");
    return;
  }

  try {
    setPlayEnabled(false);
    setPlayLabel("Creating run...");
    setStatus("Requesting a run...", "info");
    const data = await postJson("/api/runs", {}, state.accessToken);
    state.runId = data.run_id;
    state.gameToken = data.game_token;
    setRunId(data.run_id);
    await connectWebSocket(data.ws_url, data.run_id, data.game_token);
  } catch (err) {
    setStatus(err.message, "error");
    setPlayEnabled(true);
    setPlayLabel(initialPlayLabel);
  }
}

async function connectWebSocket(wsUrl, runId, gameToken) {
  if (state.ws) {
    state.ws.close();
  }

  setWsState("connecting", "Connecting");
  setPlayLabel("Connecting...");
  setDisconnectEnabled(true);
  const ws = new WebSocket(wsUrl);
  state.ws = ws;

  ws.addEventListener("open", () => {
    setStatus("WebSocket connected. Sending handshake...", "info");
    const payload = {
      type: "hello",
      run_id: runId,
      token: gameToken,
    };
    logWs("send", sanitizePacket(payload));
    ws.send(JSON.stringify(payload));
  });

  ws.addEventListener("message", (event) => {
    let message;
    try {
      message = JSON.parse(event.data);
    } catch (err) {
      return;
    }
    logWs("recv", sanitizePacket(message));
    handleMessage(message);
  });

  ws.addEventListener("close", () => {
    setWsState("offline", "Disconnected");
    setStatus("WebSocket closed.", "warning");
    state.connected = false;
    state.ws = null;
    setPlayEnabled(!!state.accessToken);
    setPlayLabel(state.hasConnected ? "Reconnect" : initialPlayLabel);
    setDisconnectEnabled(false);
    stopInputLoop();
  });

  ws.addEventListener("error", () => {
    setWsState("error", "Error");
    setStatus("WebSocket error.", "error");
    state.connected = false;
    state.ws = null;
    setPlayEnabled(!!state.accessToken);
    setPlayLabel(state.hasConnected ? "Reconnect" : initialPlayLabel);
    setDisconnectEnabled(false);
  });
}

function handleMessage(message) {
  if (message.type === "welcome") {
    state.tickHz = message.tick_hz;
    state.snapshotHz = message.snapshot_hz;
    setWsState("live", "Live");
    setStatus("Handshake complete. Streaming snapshots.", "success");
    state.connected = true;
    state.hasConnected = true;
    setPlayEnabled(false);
    setPlayLabel("Reconnect");
    setDisconnectEnabled(true);
    startInputLoop();
    return;
  }

  if (message.type === "snapshot") {
    state.snapshot = message;
    setTick(message.tick);
    setPlayerCount(message.players ? message.players.length : 0);
  }
}

function startInputLoop() {
  stopInputLoop();
  const interval = 1000 / CONFIG.inputHz;
  state.inputTimer = window.setInterval(sendInput, interval);
}

function stopInputLoop() {
  if (state.inputTimer) {
    window.clearInterval(state.inputTimer);
    state.inputTimer = null;
  }
}

function sendInput() {
  if (!state.ws || state.ws.readyState !== WebSocket.OPEN) {
    return;
  }
  const move = computeMoveVector(pressedKeys);
  state.inputSeq += 1;
  const payload = {
    type: "input",
    seq: state.inputSeq,
    move,
  };
  logWs("send", sanitizePacket(payload));
  state.ws.send(JSON.stringify(payload));
}

function resizeCanvas() {
  const rect = elements.canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  elements.canvas.width = Math.floor(rect.width * dpr);
  elements.canvas.height = Math.floor(rect.height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function drawGrid(arenaSize, scale, offsetX, offsetY) {
  ctx.save();
  ctx.strokeStyle = "rgba(255, 255, 255, 0.06)";
  ctx.lineWidth = 1;
  const step = CONFIG.gridStep;
  for (let x = 0; x <= arenaSize; x += step) {
    const screenX = x * scale + offsetX;
    ctx.beginPath();
    ctx.moveTo(screenX, offsetY);
    ctx.lineTo(screenX, arenaSize * scale + offsetY);
    ctx.stroke();
  }
  for (let y = 0; y <= arenaSize; y += step) {
    const screenY = y * scale + offsetY;
    ctx.beginPath();
    ctx.moveTo(offsetX, screenY);
    ctx.lineTo(arenaSize * scale + offsetX, screenY);
    ctx.stroke();
  }
  ctx.restore();
}

function render() {
  const width = elements.canvas.clientWidth;
  const height = elements.canvas.clientHeight;
  ctx.clearRect(0, 0, width, height);
  const scale = Math.min(width, height) / state.arenaSize;
  const arenaWidth = state.arenaSize * scale;
  const arenaHeight = state.arenaSize * scale;
  const offsetX = (width - arenaWidth) / 2;
  const offsetY = (height - arenaHeight) / 2;

  drawGrid(state.arenaSize, scale, offsetX, offsetY);

  const snapshot = state.snapshot;
  ctx.save();
  ctx.strokeStyle = "rgba(255, 255, 255, 0.2)";
  ctx.lineWidth = 2;
  ctx.strokeRect(offsetX, offsetY, arenaWidth, arenaHeight);
  ctx.restore();

  if (snapshot && snapshot.players) {
    const you = snapshot.you;
    snapshot.players.forEach((player) => {
      const x = player.x * scale + offsetX;
      const y = player.y * scale + offsetY;
      const isYou = player.is_you || (you && player.id === you.id);
      ctx.beginPath();
      ctx.fillStyle = isYou ? "#ff6b3d" : "#1f9bb3";
      ctx.arc(
        x,
        y,
        isYou ? CONFIG.playerRadiusSelf : CONFIG.playerRadius,
        0,
        Math.PI * 2
      );
      ctx.fill();
      if (isYou) {
        ctx.strokeStyle = "rgba(255, 255, 255, 0.8)";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    });
  }

  requestAnimationFrame(render);
}

window.addEventListener("resize", () => {
  resizeCanvas();
});

window.addEventListener("keydown", (event) => {
  pressedKeys.add(event.code);
});

window.addEventListener("keyup", (event) => {
  pressedKeys.delete(event.code);
});

elements.registerBtn.addEventListener("click", () => handleAuth("register"));
elements.authForm.addEventListener("submit", (event) => {
  event.preventDefault();
  handleAuth("login");
});
elements.playBtn.addEventListener("click", () => createRun());
elements.disconnectBtn.addEventListener("click", () => {
  if (state.ws) {
    setStatus("Disconnecting...", "warning");
    setPlayEnabled(false);
    setDisconnectEnabled(false);
    state.ws.close(1000, "Client disconnect");
  }
});

setStatus("Ready to authenticate.", "neutral");
setWsState("offline", "Disconnected");
setDisconnectEnabled(false);
resizeCanvas();
render();
