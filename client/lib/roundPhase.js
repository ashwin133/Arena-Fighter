/**
 * Convert a phase timer value to user-facing whole seconds.
 * @param {number|undefined} value
 * @returns {number}
 */
const toCountdownSeconds = (value) => {
  if (!Number.isFinite(value)) {
    return 0;
  }
  return Math.max(0, Math.ceil(value));
};

/**
 * Build overlay content for round lifecycle states.
 * @param {{ phase?: string, round?: number, last_completed_round?: number|null, phase_remaining_seconds?: number, last_round_top_players?: Array<{ rank: number, id: string, score: number }> }} snapshot
 * @param {string|null} currentPlayerId
 * @returns {{ visible: boolean, title?: string, subtitle?: string, standings?: Array<{ rank: number, id: string, score: number }> }}
 */
export const buildRoundOverlay = (snapshot, currentPlayerId) => {
  const phase = snapshot?.phase;
  if (phase === "active") {
    return { visible: false };
  }

  const standings = Array.isArray(snapshot?.last_round_top_players)
    ? snapshot.last_round_top_players.map((entry) => ({
        rank: entry.rank,
        id: currentPlayerId && entry.id === currentPlayerId ? "You" : entry.id,
        score: entry.score,
      }))
    : [];

  if (phase === "round_end") {
    const completedRound = Number.isInteger(snapshot?.last_completed_round)
      ? snapshot.last_completed_round
      : snapshot?.round;
    return {
      visible: true,
      title: `Round ${completedRound} complete`,
      subtitle: "Top 5 players this round.",
      standings,
    };
  }

  if (phase === "countdown") {
    return {
      visible: true,
      title: `Next game starts in ${toCountdownSeconds(snapshot?.phase_remaining_seconds)}s`,
      subtitle: "Get ready.",
      standings,
    };
  }

  if (phase === "waiting") {
    return {
      visible: true,
      title: "Waiting for players",
      subtitle: "A round starts when at least one player is in this lobby.",
      standings: [],
    };
  }

  return { visible: false };
};
