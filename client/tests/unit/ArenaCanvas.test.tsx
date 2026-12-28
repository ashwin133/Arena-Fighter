import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { ArenaCanvas } from "../../src/components/ArenaCanvas";
import type { FrameSource, RenderSnapshot } from "../../src/game/FrameSource";
import { GameStore } from "../../src/game/GameStore";
import { renderArena } from "../../src/game/renderer";
import { snapshotMessageSchema } from "../../src/protocol/schemas";

vi.mock("../../src/game/renderer", () => ({
  renderArena: vi.fn(),
  resizeCanvas: vi.fn(),
}));

const pending = new Map<number, FrameRequestCallback>();

beforeEach(() => {
  let nextId = 0;
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
    nextId += 1;
    pending.set(nextId, callback);
    return nextId;
  });
  vi.stubGlobal("cancelAnimationFrame", (id: number) => pending.delete(id));
  vi.stubGlobal("matchMedia", () => ({ matches: true }));
  vi.stubGlobal("ResizeObserver", class {
    observe() {}
    disconnect() {}
  });
});

afterEach(() => {
  pending.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

function paint(browserTimeMs: number) {
  expect(pending.size).toBe(1);
  const [[id, callback]] = pending;
  pending.delete(id);
  callback(browserTimeMs);
}

it("interpolates the live game and draws effects on the same browser clock", () => {
  const store = new GameStore();
  const snapshot = snapshotMessageSchema.parse({
    type: "snapshot", tick: 1, round: 1, phase: "active", phase_remaining_seconds: 60,
    elapsed_seconds: 0, round_elapsed_seconds: 0, you: null, players: [],
    combat: { player_radius: 30, gun_barrel_length: 60, projectile_radius: 4 },
  });
  const clock = vi.spyOn(performance, "now").mockReturnValue(1000);
  store.receive(snapshot);
  const next = { ...snapshot, tick: 2 };
  store.receive(next);
  clock.mockRestore();

  render(<ArenaCanvas source={store} label="Live Arena Fighter match" />);
  paint(1025);

  // At the default 20 Hz, 25 ms is halfway through the snapshot window.
  expect(renderArena).toHaveBeenCalledWith(
    screen.getByRole("img", { name: "Live Arena Fighter match" }),
    expect.objectContaining({ previous: snapshot, current: next, alpha: 0.5 }),
    1025,
    true,
  );
});

it("keeps paused effects frozen, supports seeking backwards and cancels stale frames", () => {
  const snapshot: RenderSnapshot = {
    previous: null, current: null, alpha: 1, hits: new Map(), welcome: null,
  };
  let timeMs = 450;
  const replay: FrameSource = { getFrame: () => ({ snapshot, timeMs }) };
  const view = render(<ArenaCanvas source={replay} label="Replay" />);
  const canvas = screen.getByRole("img", { name: "Replay" });

  paint(1000);
  paint(2000);
  timeMs = 125;
  paint(3000);
  expect(vi.mocked(renderArena).mock.calls).toEqual([
    [canvas, snapshot, 450, true],
    [canvas, snapshot, 450, true],
    [canvas, snapshot, 125, true],
  ]);

  view.rerender(<ArenaCanvas source={new GameStore()} label="Live match" />);
  paint(4000);
  expect(renderArena).toHaveBeenLastCalledWith(canvas, expect.anything(), 4000, true);
  view.unmount();
  expect(pending.size).toBe(0);
});
