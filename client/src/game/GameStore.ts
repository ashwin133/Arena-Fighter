import type {
  RunResponse,
  ServerMessage,
  SnapshotMessage,
  WelcomeMessage,
} from "../protocol/types";
import type { FrameSource, RenderFrame, RenderSnapshot } from "./FrameSource";

export type ConnectionState = "idle" | "connecting" | "live" | "closed" | "error";

export interface GameState {
  connection: ConnectionState;
  run: RunResponse | null;
  welcome: WelcomeMessage | null;
  snapshot: SnapshotMessage | null;
  error: string | null;
}

const INITIAL_STATE: GameState = {
  connection: "idle",
  run: null,
  welcome: null,
  snapshot: null,
  error: null,
};

export class GameStore implements FrameSource {
  private state: GameState = INITIAL_STATE;
  private hits = new Map<string, number>();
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
    const previous = this.state.snapshot;
    this.previousSnapshot = previous?.round === message.round ? previous : null;
    this.snapshotReceivedAt = performance.now();
    const hits = new Map<string, number>();
    const previousPlayers = new Map(this.previousSnapshot?.players.map((item) => [item.id, item]));
    for (const player of message.players) {
      const prior = previousPlayers.get(player.id);
      if (!prior) continue;
      const lastHit = this.hits.get(player.id);
      // Space out visual pulses even when a volley spans several snapshots.
      if (lastHit !== undefined && this.snapshotReceivedAt - lastHit < 400) {
        hits.set(player.id, lastHit);
      } else if ((player.hit_count ?? 0) > (prior.hit_count ?? 0)) {
        hits.set(player.id, this.snapshotReceivedAt);
      }
    }
    this.hits = hits;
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

  getFrame(browserTimeMs: number): RenderFrame {
    return {
      snapshot: this.getRenderSnapshot(browserTimeMs),
      timeMs: browserTimeMs,
    };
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
      hits: this.hits,
      welcome: this.state.welcome,
    };
  }

  private update(next: GameState): void {
    if (!next.snapshot) this.hits = new Map();
    this.state = next;
    this.listeners.forEach((listener) => listener());
  }
}
