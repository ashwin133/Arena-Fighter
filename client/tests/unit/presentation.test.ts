import { describe, expect, it } from "vitest";

import { buildRoundOverlay, formatElapsedTime } from "../../src/domain/presentation";
import type { SnapshotMessage } from "../../src/protocol/types";

function snapshot(overrides: Partial<SnapshotMessage> = {}): SnapshotMessage {
  return {
    type: "snapshot",
    lobby_id: "lobby-1",
    max_players: 4,
    tick: 1,
    round: 2,
    phase: "active",
    phase_remaining_seconds: 0,
    elapsed_seconds: 1,
    round_elapsed_seconds: 1,
    last_completed_round: null,
    last_round_top_players: [],
    you: null,
    players: [],
    projectiles: [],
    combat: { player_radius: 30, gun_barrel_length: 60, projectile_radius: 4 },
    ...overrides,
  };
}

describe("match presentation", () => {
  it("names the trained opponent in the round standings", () => {
    const result = buildRoundOverlay(snapshot({
      lobby_id: "agent-duel",
      phase: "round_end",
      last_round_top_players: [{ rank: 1, id: "bot-1", score: 2 }],
    }), "you");
    expect(result.standings?.[0].id).toBe("REINFORCE 65K");
  });

  it("formats elapsed time", () => {
    expect(formatElapsedTime(125.9)).toBe("02:05");
    expect(formatElapsedTime(-4)).toBe("00:00");
  });

  it("hides the overlay during an active round", () => {
    expect(buildRoundOverlay(snapshot(), "you")).toEqual({ visible: false });
  });

  it("builds countdown and current-player standings", () => {
    const overlay = buildRoundOverlay(
      snapshot({
        phase: "countdown",
        phase_remaining_seconds: 9.2,
        last_round_top_players: [{ rank: 1, id: "you", score: 8 }],
      }),
      "you",
    );
    expect(overlay.title).toBe("Deploying in 10");
    expect(overlay.standings?.[0].id).toBe("You");
  });
});
