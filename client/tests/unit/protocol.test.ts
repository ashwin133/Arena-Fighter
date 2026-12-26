import { describe, expect, it, vi } from "vitest";

import { GameStore } from "../../src/game/GameStore";
import { serverMessageSchema, snapshotMessageSchema } from "../../src/protocol/schemas";

describe("server protocol validation", () => {
  it("accepts a complete welcome message", () => {
    const parsed = serverMessageSchema.safeParse({
      type: "welcome",
      your_id: "pilot",
      lobby_id: "lobby-1",
      max_players: 4,
      tick_hz: 60,
      snapshot_hz: 20,
      combat: { player_radius: 30, gun_barrel_length: 60, projectile_radius: 4 },
    });
    expect(parsed.success).toBe(true);
  });

  it("rejects malformed snapshots at the network boundary", () => {
    expect(serverMessageSchema.safeParse({ type: "snapshot", tick: "bad" }).success).toBe(false);
  });
});

it("detects hits even with unchanged scores and never replays the initial snapshot", () => {
  const store = new GameStore();
  const snapshot = (hits: number, round = 1) => snapshotMessageSchema.parse({
    type: "snapshot", tick: 1, round, phase: "active", phase_remaining_seconds: 60,
    elapsed_seconds: 0, round_elapsed_seconds: 0, you: null,
    players: [{ id: "pilot", x: 5, y: 10, hit_count: hits, frozen: true, freeze_fraction: 0.5 }],
    combat: { player_radius: 30, gun_barrel_length: 60, projectile_radius: 4 },
  });
  const clock = vi.spyOn(performance, "now").mockReturnValue(1000);
  store.receive(snapshot(3));
  expect(store.getRenderSnapshot(0).hits.size).toBe(0);
  store.receive(snapshot(4));
  const frame = store.getRenderSnapshot(0);
  expect(frame.current?.players[0]?.freeze_fraction).toBe(0.5);
  expect(frame.current?.players[0]?.frozen).toBe(true);
  expect(frame.hits.has("pilot")).toBe(true);
  store.receive(snapshot(4));
  expect(store.getRenderSnapshot(0).hits.get("pilot")).toBe(frame.hits.get("pilot"));
  clock.mockReturnValue(1100);
  store.receive(snapshot(5));
  expect(store.getRenderSnapshot(1100).hits.get("pilot")).toBe(1000);
  clock.mockReturnValue(1400);
  store.receive(snapshot(6));
  expect(store.getRenderSnapshot(1400).hits.get("pilot")).toBe(1400);
  clock.mockRestore();
  store.receive(snapshot(0, 2));
  expect(store.getRenderSnapshot(0).hits.size).toBe(0);
});
