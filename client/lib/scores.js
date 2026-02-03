/**
 * Build a scoreboard list from the latest snapshot.
 * @param {import("./types.js").SnapshotMessage | null | undefined} snapshot
 * @returns {{ id: string, score: number, isYou: boolean }[]}
 */
export const buildScoreboard = (snapshot) => {
  if (!snapshot || !Array.isArray(snapshot.players)) {
    return [];
  }

  const youId = snapshot.you ? snapshot.you.id : null;
  const entries = snapshot.players.map((player) => {
    const score =
      typeof player.score === "number" && Number.isFinite(player.score)
        ? player.score
        : 0;
    const isYou = Boolean(player.is_you) || (youId && player.id === youId);
    return { id: player.id, score, isYou };
  });

  entries.sort((a, b) => {
    if (b.score !== a.score) {
      return b.score - a.score;
    }
    return a.id.localeCompare(b.id);
  });

  return entries;
};
