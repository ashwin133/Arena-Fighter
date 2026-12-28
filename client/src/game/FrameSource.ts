import type { SnapshotMessage, WelcomeMessage } from "../protocol/types";

export interface RenderSnapshot {
  arenaSize?: number;
  selfLabel?: string;
  trail?: readonly SnapshotMessage[];
  previous: SnapshotMessage | null;
  current: SnapshotMessage | null;
  alpha: number;
  hits: ReadonlyMap<string, number>;
  welcome: WelcomeMessage | null;
}

export interface RenderFrame {
  snapshot: RenderSnapshot;
  /** Time used for animation and hit effects, on the same clock as snapshot.hits. */
  timeMs: number;
}

export interface FrameSource {
  /** Live games use browser time. Replays can pause or seek independently. */
  getFrame(browserTimeMs: number): RenderFrame;
}
