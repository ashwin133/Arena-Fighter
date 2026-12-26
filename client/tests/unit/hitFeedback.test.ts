import { expect, it, vi } from "vitest";

import { attachHitFeedback } from "../../src/audio/hitFeedback";
import { GameStore } from "../../src/game/GameStore";
import { snapshotMessageSchema } from "../../src/protocol/schemas";

it("dings for scoring hits including trades, excluding self-hits and round resets", () => {
  const tones: string[] = [];
  const parameter = {
    setValueAtTime: vi.fn(),
    linearRampToValueAtTime: vi.fn(),
    exponentialRampToValueAtTime: vi.fn(),
  };
  vi.stubGlobal("AudioContext", class {
    state = "running";
    currentTime = 0;
    close = vi.fn();
    createGain = () => ({ gain: parameter, connect: vi.fn() });
    createOscillator = () => ({
      type: "sine",
      frequency: parameter,
      connect: (node: AudioNode) => node,
      start() { tones.push(this.type); },
      stop: vi.fn(),
    });
  });
  const store = new GameStore();
  const receive = (score: number, hits: number, round = 1, scoring_hits?: number) => {
    const pilot = { id: "pilot", x: 0, y: 0, score, hit_count: hits, scoring_hits };
    store.receive(snapshotMessageSchema.parse({
      type: "snapshot", tick: 1, round, phase: "active", phase_remaining_seconds: 60,
      elapsed_seconds: 0, round_elapsed_seconds: 0, you: pilot, players: [pilot],
      combat: { player_radius: 30, gun_barrel_length: 60, projectile_radius: 4 },
    }));
  };
  const detach = attachHitFeedback(store, true);
  try {
    window.dispatchEvent(new KeyboardEvent("keydown"));
    receive(-3, 3);
    receive(-2, 3);
    receive(-2, 3);
    expect(tones).toEqual(["sine"]);
    receive(-3, 4);
    expect(tones).toEqual(["sine", "sawtooth"]);
    const later = performance.now() + 200;
    const clock = vi.spyOn(performance, "now").mockReturnValue(later);
    receive(-3, 5);
    clock.mockRestore();
    receive(0, 0, 2);
    receive(0, 0, 3, 0);
    receive(1, 0, 3, 0);
    expect(tones.filter((type) => type === "sine")).toHaveLength(2);
    receive(1, 0, 3, 1);
    receive(1, 0, 3, 1);
    expect(tones.filter((type) => type === "sine")).toHaveLength(3);
    expect(tones.filter((type) => type === "sawtooth")).toHaveLength(2);
  } finally {
    detach();
    vi.unstubAllGlobals();
  }
});
