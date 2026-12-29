import { compactPlayerLabel } from "./leaderboard";
import type { RoundStanding, SnapshotMessage } from "../protocol/types";

export function formatElapsedTime(seconds: number): string {
  const safeSeconds = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds)) : 0;
  const minutes = Math.floor(safeSeconds / 60);
  return `${String(minutes).padStart(2, "0")}:${String(safeSeconds % 60).padStart(2, "0")}`;
}

export interface RoundOverlayModel {
  visible: boolean;
  eyebrow?: string;
  title?: string;
  subtitle?: string;
  standings?: RoundStanding[];
}

export function buildRoundOverlay(
  snapshot: SnapshotMessage | null,
  currentPlayerId: string | null,
): RoundOverlayModel {
  if (!snapshot || !["round_end", "countdown"].includes(snapshot.phase)) {
    return { visible: false };
  }

  const standings = snapshot.last_round_top_players.map((entry) => ({
    ...entry,
    id: entry.id === currentPlayerId ? "You" : compactStandingId(entry.id, snapshot.lobby_id),
  }));
  if (snapshot.phase === "round_end") {
    return {
      visible: true,
      eyebrow: "Standings locked",
      title: `Round ${snapshot.last_completed_round ?? snapshot.round} complete`,
      subtitle: "Scores have been secured. Catch your breath.",
      standings,
    };
  }

  const seconds = Math.max(0, Math.ceil(snapshot.phase_remaining_seconds));
  return {
    visible: true,
    eyebrow: "Next engagement",
    title: `Deploying in ${seconds}`,
    subtitle: "Positions and scores reset when the countdown ends.",
    standings,
  };
}

function compactStandingId(id: string, lobbyId?: string | null): string {
  if (lobbyId === "agent-duel") return compactPlayerLabel(id, lobbyId);
  return id.length <= 16 ? id : `${id.slice(0, 8)}…`;
}
