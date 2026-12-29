import { describe, expect, it } from "vitest";

import { buildLeaderboardRows, compactPlayerLabel } from "../../src/domain/leaderboard";
import type { SnapshotPlayer } from "../../src/protocol/types";

function player(id: string, score: number): SnapshotPlayer {
  return { id, score, x: 0, y: 0, gun_angle: 0, is_you: id === "you" };
}

describe("leaderboard presentation", () => {
  it("labels the trained opponent only in Agent Duel", () => {
    expect(compactPlayerLabel("bot-1", "agent-duel")).toBe("REINFORCE 65K");
    expect(compactPlayerLabel("bot-1", "lobby-1")).toBe("bot-1");
  });

  it("returns the top five plus the current pilot", () => {
    const rows = buildLeaderboardRows(
      [
        player("a", 10),
        player("b", 9),
        player("c", 8),
        player("d", 7),
        player("e", 6),
        player("you", -1),
      ],
      "you",
    );
    expect(rows).toHaveLength(6);
    expect(rows[0]).toMatchObject({ id: "a", rank: 1 });
    expect(rows[5]).toMatchObject({ label: "You", rank: 6, isYou: true });
  });

  it("uses stable alphabetical tie breaking", () => {
    expect(buildLeaderboardRows([player("z", 2), player("a", 2)], null)[0].id).toBe("a");
  });

  it("compacts long player ids", () => {
    expect(compactPlayerLabel("1234567890abcdef")).toBe("123456…cdef");
  });
});
