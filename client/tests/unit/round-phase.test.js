import { describe, expect, it } from "vitest";

import { buildRoundOverlay } from "../../lib/roundPhase.js";

describe("buildRoundOverlay", () => {
  it("hides overlay during active phase", () => {
    expect(buildRoundOverlay({ phase: "active" }, null)).toEqual({ visible: false });
  });

  it("renders round-end standings and labels current player", () => {
    const overlay = buildRoundOverlay(
      {
        phase: "round_end",
        last_completed_round: 2,
        last_round_top_players: [
          { rank: 1, id: "u-1", score: 10 },
          { rank: 2, id: "u-2", score: 7 },
        ],
      },
      "u-2"
    );

    expect(overlay.visible).toBe(true);
    expect(overlay.title).toBe("Round 2 complete");
    expect(overlay.standings).toEqual([
      { rank: 1, id: "u-1", score: 10 },
      { rank: 2, id: "You", score: 7 },
    ]);
  });

  it("shows countdown seconds rounded up", () => {
    const overlay = buildRoundOverlay(
      {
        phase: "countdown",
        phase_remaining_seconds: 9.2,
      },
      null
    );

    expect(overlay.visible).toBe(true);
    expect(overlay.title).toContain("10s");
  });
});
