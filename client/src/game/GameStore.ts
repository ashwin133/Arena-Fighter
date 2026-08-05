import type {
  RunResponse,
  ServerMessage,
  SnapshotMessage,
  WelcomeMessage,
} from "../protocol/types";

export type ConnectionState = "idle" | "connecting" | "live" | "closed" | "error";

export interface GameState {
  connection: ConnectionState;
  run: RunResponse | null;
  welcome: WelcomeMessage | null;
  snapshot: SnapshotMessage | null;
  error: string | null;
}

export interface RenderSnapshot {
  previous: SnapshotMessage | null;
  current: SnapshotMessage | null;
  alpha: number;
  welcome: WelcomeMessage | null;
}

const INITIAL_STATE: GameState = {
  connection: "idle",
  run: null,
  welcome: null,
  snapshot: null,
  error: null,
};

export class GameStore {
  private state: GameState = INITIAL_STATE;
  private listeners = new Set<() => void>();
  private previousSnapshot: SnapshotMessage | null = null;
  private snapshotReceivedAt = 0;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  readonly getState = (): GameState => this.state;

  beginConnection(run: RunResponse): void {
    this.previousSnapshot = null;
    this.snapshotReceivedAt = 0;
    this.update({
      connection: "connecting",
      run,
      welcome: null,
      snapshot: null,
      error: null,
    });
  }

  receive(message: ServerMessage): void {
    if (message.type === "welcome") {
      this.update({ ...this.state, connection: "live", welcome: message, error: null });
      return;
    }
    this.previousSnapshot = this.state.snapshot;
    this.snapshotReceivedAt = performance.now();
    this.update({ ...this.state, snapshot: message });
  }

  close(reason: string | null = null): void {
    this.update({
      ...this.state,
      connection: "closed",
      error: reason,
    });
  }

  fail(message: string): void {
    this.update({ ...this.state, connection: "error", error: message });
  }

  reset(): void {
    this.previousSnapshot = null;
    this.snapshotReceivedAt = 0;
    this.update(INITIAL_STATE);
  }

  getRenderSnapshot(now: number): RenderSnapshot {
    const snapshotHz = this.state.welcome?.snapshot_hz ?? 20;
    const snapshotWindowMs = 1000 / snapshotHz;
    const alpha =
      this.snapshotReceivedAt > 0
        ? Math.min(1, Math.max(0, (now - this.snapshotReceivedAt) / snapshotWindowMs))
        : 1;
    return {
      previous: this.previousSnapshot,
      current: this.state.snapshot,
      alpha,
      welcome: this.state.welcome,
    };
  }

  private update(next: GameState): void {
    this.state = next;
    this.listeners.forEach((listener) => listener());
  }
}
