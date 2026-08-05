import { serverMessageSchema } from "../protocol/schemas";
import type { HelloMessage, InputMessage, RunResponse } from "../protocol/types";
import { GameStore } from "./GameStore";
import { InputController } from "./InputController";

type SocketFactory = (url: string) => WebSocket;

export function resolveWebSocketUrl(pathOrUrl: string, location = window.location): string {
  if (pathOrUrl.startsWith("ws://") || pathOrUrl.startsWith("wss://")) {
    return pathOrUrl;
  }
  const path = pathOrUrl.startsWith("/") ? pathOrUrl : `/${pathOrUrl}`;
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${location.host}${path}`;
}

export class GameSession {
  readonly store = new GameStore();
  private socket: WebSocket | null = null;
  private readonly input = new InputController((message) => this.send(message));

  constructor(private readonly socketFactory: SocketFactory = (url) => new WebSocket(url)) {}

  connect(run: RunResponse): void {
    this.disconnect(false);
    this.store.beginConnection(run);
    const url = resolveWebSocketUrl(run.ws_path);
    const socket = this.socketFactory(url);
    this.socket = socket;

    socket.addEventListener("open", () => {
      if (this.socket !== socket) return;
      const hello: HelloMessage = {
        type: "hello",
        run_id: run.run_id,
        token: run.game_token,
      };
      socket.send(JSON.stringify(hello));
    });

    socket.addEventListener("message", (event) => {
      if (this.socket !== socket) return;
      let payload: unknown;
      try {
        payload = JSON.parse(String(event.data)) as unknown;
      } catch {
        this.store.fail("The arena sent an unreadable message.");
        return;
      }
      const parsed = serverMessageSchema.safeParse(payload);
      if (!parsed.success) {
        if (import.meta.env.DEV) console.warn("Invalid WebSocket message", parsed.error.flatten());
        this.store.fail("The arena protocol returned an unexpected message.");
        return;
      }
      this.store.receive(parsed.data);
      if (parsed.data.type === "welcome") this.input.start();
    });

    socket.addEventListener("close", (event) => {
      if (this.socket !== socket) return;
      this.socket = null;
      this.input.stop();
      const reason = event.reason || (event.wasClean ? null : "The arena connection was interrupted.");
      this.store.close(reason);
    });

    socket.addEventListener("error", () => {
      if (this.socket !== socket) return;
      this.store.fail("Unable to reach the arena server.");
    });
  }

  disconnect(reset = true): void {
    const socket = this.socket;
    this.socket = null;
    this.input.stop();
    if (socket && socket.readyState < WebSocket.CLOSING) {
      socket.close(1000, "Player left arena");
    }
    if (reset) this.store.reset();
  }

  dispose(): void {
    this.disconnect();
  }

  private send(message: InputMessage): void {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(message));
    }
  }
}
