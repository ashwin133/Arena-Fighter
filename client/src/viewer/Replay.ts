import type { FrameSource, RenderFrame } from "../game/FrameSource";
import type { SnapshotMessage } from "../protocol/types";

export class Replay implements FrameSource {
  private position = 0;
  private lastTimeMs = 0;
  private hitHistory: ReadonlyMap<string, number>[] = [];
  playing = false;
  speed = 1;
  private trails = true;

  toggleTrails() {
    this.trails = !this.trails;
    return this.trails;
  }

  constructor(
    private frames: SnapshotMessage[],
    private hz: number,
    private arenaSize = 2000,
  ) {
    // Keep a stable hit map per tick so a seek never inherits future effects.
    let hits = new Map<string, number>();
    frames.forEach((frame, tick) => {
      const previous = frames[tick - 1];
      for (const player of frame.players) {
        const prior = previous?.players.find((p) => p.id === player.id);
        if (prior && (player.hit_count ?? 0) > (prior.hit_count ?? 0)) {
          hits = new Map(hits);
          hits.set(player.id, (tick * 1000) / hz);
        }
      }
      this.hitHistory.push(hits);
    });
  }

  get tick() {
    return Math.floor(this.position);
  }
  get end() {
    return this.frames.length - 1;
  }

  play(now: number) {
    if (this.tick === this.end) this.position = 0;
    this.lastTimeMs = now;
    this.playing = true;
  }

  pause(now: number) {
    this.advance(now);
    this.playing = false;
  }

  seek(tick: number) {
    this.playing = false;
    this.position = Math.min(this.end, Math.max(0, Math.round(tick)));
  }

  setSpeed(speed: number, now: number) {
    this.advance(now);
    this.speed = speed;
  }

  private advance(now: number) {
    if (!this.playing || now <= this.lastTimeMs) return;
    this.position += ((now - this.lastTimeMs) * this.hz * this.speed) / 1000;
    this.lastTimeMs = now;
    if (this.position >= this.end) this.seek(this.end);
  }

  getFrame(now: number): RenderFrame {
    this.advance(now);
    const tick = this.tick;
    // Interpolate back from the next positions. Discrete state (hits, score,
    // projectiles) belongs to the current tick until the next one is reached.
    return {
      timeMs: (this.position * 1000) / this.hz,
      snapshot: {
        current: this.frames[tick],
        previous: this.frames[tick + 1] ?? null,
        alpha: 1 - (this.position - tick),
        hits: this.hitHistory[tick],
        arenaSize: this.arenaSize,
        welcome: null,
        selfLabel: "AGENT",
        trail: this.trails ? this.frames.slice(Math.max(0, tick - this.hz), tick + 1) : undefined,
      },
    };
  }
}
