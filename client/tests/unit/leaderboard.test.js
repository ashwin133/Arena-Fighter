import { describe, expect, it } from "vitest";

import { buildLeaderboardRows } from "../../lib/leaderboard.js";

describe("buildLeaderboardRows", () => {
  it("returns top five and appends current player when outside top five", () => {
    const rows = buildLeaderboardRows(
      [
        { id: "a", score: 10 },
        { id: "b", score: 9 },
        { id: "c", score: 8 },
        { id: "d", score: 7 },
        { id: "e", score: 6 },
        { id: "you", score: -1 },
      ],
      "you"
    );

    expect(rows).toHaveLength(6);
    expect(rows[0]).toMatchObject({ id: "a", rank: 1, score: 10 });
    expect(rows[5]).toMatchObject({ id: "you", rank: 6, isYou: true, score: -1 });
  });

  it("does not duplicate current player when already in top five", () => {
    const rows = buildLeaderboardRows(
      [
        { id: "you", score: 10 },
        { id: "b", score: 9 },
        { id: "c", score: 8 },
        { id: "d", score: 7 },
        { id: "e", score: 6 },
        { id: "f", score: 5 },
      ],
      "you"
    );

    expect(rows).toHaveLength(5);
    expect(rows.filter((row) => row.id === "you")).toHaveLength(1);
  });

  it("handles missing players and score values", () => {
    const rows = buildLeaderboardRows(undefined, "you");
    expect(rows).toEqual([]);

    const fallback = buildLeaderboardRows([{ id: "you" }, { id: "x", score: 0 }], "you");
    expect(fallback[0].id).toBe("x");
    expect(fallback[1]).toMatchObject({ id: "you", score: 0, isYou: true });
  });
});
