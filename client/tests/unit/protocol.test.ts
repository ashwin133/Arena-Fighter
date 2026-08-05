import { describe, expect, it } from "vitest";

import { serverMessageSchema } from "../../src/protocol/schemas";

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
