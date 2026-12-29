import type { SnapshotPlayer } from "../protocol/types";

export interface LeaderboardRow {
  id: string;
  label: string;
  score: number;
  rank: number;
  isYou: boolean;
}

export const DUEL_BOT_NAME = "REINFORCE 65K";

export function compactPlayerLabel(id: string, lobbyId?: string | null): string {
  if (lobbyId === "agent-duel" && id === "bot-1") return DUEL_BOT_NAME;
  return id.length <= 12 ? id : `${id.slice(0, 6)}…${id.slice(-4)}`;
}

export function buildLeaderboardRows(
  players: readonly SnapshotPlayer[] | undefined,
  currentPlayerId: string | null,
  limit = 5,
  lobbyId?: string | null,
): LeaderboardRow[] {
  if (!players?.length) return [];

  const ranked = [...players]
    .sort((left, right) => right.score - left.score || left.id.localeCompare(right.id))
    .map((player, index) => ({
      id: player.id,
      label: player.id === currentPlayerId ? "You" : compactPlayerLabel(player.id, lobbyId),
      score: player.score,
      rank: index + 1,
      isYou: player.id === currentPlayerId,
    }));

  const top = ranked.slice(0, limit);
  const current = ranked.find((row) => row.isYou);
  if (!current || top.some((row) => row.isYou)) return top;
  return [...top, current];
}
