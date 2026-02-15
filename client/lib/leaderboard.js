const SCOREBOARD_LIMIT = 5;

const comparePlayers = (a, b) => {
  if (a.score !== b.score) {
    return b.score - a.score;
  }
  return a.id.localeCompare(b.id);
};

const normalizePlayer = (player) => ({
  id: player.id,
  score: Number.isFinite(player.score) ? player.score : 0,
});

/**
 * Build scoreboard rows for top 5 players plus the current player if needed.
 * @param {Array<{ id: string, score?: number }>|undefined} players
 * @param {string|null} currentPlayerId
 * @returns {Array<{ id: string, score: number, rank: number, isYou: boolean }>}
 */
export const buildLeaderboardRows = (players, currentPlayerId) => {
  if (!Array.isArray(players) || players.length === 0) {
    return [];
  }

  const normalized = players
    .filter((player) => player && typeof player.id === "string")
    .map(normalizePlayer)
    .sort(comparePlayers)
    .map((player, index) => ({
      id: player.id,
      score: player.score,
      rank: index + 1,
      isYou: currentPlayerId !== null && player.id === currentPlayerId,
    }));

  if (normalized.length === 0) {
    return [];
  }

  const topRows = normalized.slice(0, SCOREBOARD_LIMIT);
  if (!currentPlayerId) {
    return topRows;
  }

  const currentRow = normalized.find((row) => row.id === currentPlayerId);
  if (!currentRow) {
    return topRows;
  }

  if (topRows.some((row) => row.id === currentPlayerId)) {
    return topRows;
  }

  return [...topRows, currentRow];
};

/**
 * Convert a player id into a compact label for UI display.
 * @param {string} id
 * @returns {string}
 */
export const compactPlayerLabel = (id) => {
  if (id.length <= 10) {
    return id;
  }
  return `${id.slice(0, 6)}...${id.slice(-4)}`;
};
