import { describe, expect, it } from "vitest";

import { buildScoreboard } from "../../lib/scores.js";

describe("buildScoreboard", () => {
  it("sorts by score and marks the local player", () => {
    const snapshot = {
      you: { id: "player-b" },
      players: [
        { id: "player-a", score: 2 },
        { id: "player-c", score: 5 },
        { id: "player-b", score: 5 },
      ],
    };

    const scoreboard = buildScoreboard(snapshot);

    expect(scoreboard).toEqual([
      { id: "player-b", score: 5, isYou: true },
      { id: "player-c", score: 5, isYou: false },
      { id: "player-a", score: 2, isYou: false },
    ]);
  });

  it("defaults missing scores to zero", () => {
    const snapshot = {
      players: [{ id: "player-a" }, { id: "player-b", score: 3 }],
    };

    const scoreboard = buildScoreboard(snapshot);

    expect(scoreboard[0].score).toBe(3);
    expect(scoreboard[1].score).toBe(0);
  });
});
