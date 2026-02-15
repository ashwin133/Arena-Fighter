import { MESSAGE_TYPES } from "./constants.js";

/**
 * Remove sensitive or noisy fields from packets before logging.
 * @param {object} packet
 * @returns {object}
 */
export const sanitizePacket = (packet) => {
  if (!packet || typeof packet !== "object") {
    return packet;
  }
  if (packet.type === MESSAGE_TYPES.HELLO) {
    return { type: packet.type, run_id: packet.run_id };
  }
  if (packet.type === MESSAGE_TYPES.INPUT) {
    return { type: packet.type, seq: packet.seq, move: packet.move };
  }
  if (packet.type === MESSAGE_TYPES.SNAPSHOT) {
    const elapsedSeconds = Number.isFinite(packet.elapsed_seconds)
      ? Number(packet.elapsed_seconds.toFixed(2))
      : null;
    const roundElapsedSeconds = Number.isFinite(packet.round_elapsed_seconds)
      ? Number(packet.round_elapsed_seconds.toFixed(2))
      : null;
    return {
      type: packet.type,
      tick: packet.tick,
      round: packet.round,
      phase: packet.phase,
      phase_remaining_seconds: Number.isFinite(packet.phase_remaining_seconds)
        ? Number(packet.phase_remaining_seconds.toFixed(2))
        : null,
      elapsed_seconds: elapsedSeconds,
      round_elapsed_seconds: roundElapsedSeconds,
      players: packet.players ? packet.players.length : 0,
    };
  }
  return packet;
};

/**
 * Log websocket payloads when logging is enabled.
 * @param {string} direction
 * @param {object} payload
 * @param {object} config
 */
export const logWs = (direction, payload, config) => {
  if (!config.wsLogging) {
    return;
  }
  console.log(`[WS ${direction}]`, payload);
};

/**
 * Log websocket lifecycle events when logging is enabled.
 * @param {string} event
 * @param {object} details
 * @param {object} config
 */
export const logWsEvent = (event, details, config) => {
  if (!config.wsLogging) {
    return;
  }
  console.log(`[WS event:${event}]`, details);
};

/**
 * Resolve a ws path or url into a fully qualified ws/wss url.
 * @param {string} wsPathOrUrl
 * @returns {string}
 */
export const resolveWebSocketUrl = (wsPathOrUrl) => {
  if (!wsPathOrUrl) {
    throw new Error("Missing websocket path from /api/runs.");
  }
  if (
    wsPathOrUrl.startsWith("ws://") ||
    wsPathOrUrl.startsWith("wss://")
  ) {
    return wsPathOrUrl;
  }
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  const path = wsPathOrUrl.startsWith("/") ? wsPathOrUrl : `/${wsPathOrUrl}`;
  return `${scheme}://${window.location.host}${path}`;
};

/**
 * Create a websocket and wire standard event handlers.
 * @param {object} params
 * @returns {WebSocket}
 */
export const connectWebSocket = ({
  wsUrl,
  runId,
  gameToken,
  onOpen,
  onMessage,
  onClose,
  onError,
  onParseError,
  config,
}) => {
  const ws = new WebSocket(wsUrl);

  ws.addEventListener("open", () => {
    logWsEvent("open", { url: wsUrl }, config);
    if (onOpen) {
      onOpen();
    }
    const payload = {
      type: MESSAGE_TYPES.HELLO,
      run_id: runId,
      token: gameToken,
    };
    logWs("send", sanitizePacket(payload), config);
    ws.send(JSON.stringify(payload));
  });

  ws.addEventListener("message", (event) => {
    let message;
    try {
      message = JSON.parse(event.data);
    } catch (err) {
      logWsEvent(
        "parse_error",
        {
          error: err instanceof Error ? err.message : String(err),
          sample: String(event.data).slice(0, 200),
        },
        config
      );
      if (onParseError) {
        onParseError(err, event.data);
      }
      return;
    }
    logWs("recv", sanitizePacket(message), config);
    if (onMessage) {
      onMessage(message);
    }
  });

  ws.addEventListener("close", (event) => {
    logWsEvent(
      "close",
      {
        code: event.code,
        reason: event.reason,
        wasClean: event.wasClean,
      },
      config
    );
    if (onClose) {
      onClose(event);
    }
  });

  ws.addEventListener("error", (event) => {
    logWsEvent(
      "error",
      {
        readyState: ws.readyState,
        type: event.type,
      },
      config
    );
    if (onError) {
      onError(event);
    }
  });

  return ws;
};
