import type { ReactNode } from "react";

import { BrandMark } from "../components/BrandMark";
import { DUEL_BOT_NAME } from "../domain/leaderboard";
import type { LobbyInfo, ScoreHistoryItem, User } from "../protocol/types";

interface LobbyScreenProps {
  user: User;
  lobbies: readonly LobbyInfo[];
  selectedLobbyId: string;
  joining: boolean;
  notice: string | null;
  scores: readonly ScoreHistoryItem[];
  scoresLoading: boolean;
  musicControl?: ReactNode;
  onSelectLobby: (id: string) => void;
  onJoin: () => Promise<void>;
  onLoadScores: () => Promise<void>;
  onLogout: () => void;
}

const LOBBY_DETAILS: Record<string, { code: string; description: string; intensity: string }> = {
  "lobby-1": {
    code: "DUEL",
    description: "A focused arena for cleaner reads and decisive movement.",
    intensity: "Tactical",
  },
  "lobby-2": {
    code: "SKRM",
    description: "More crossfire, more pressure, and shifting target priority.",
    intensity: "Dynamic",
  },
  "lobby-3": {
    code: "MYHM",
    description: "Maximum capacity. Expect projectile density and pure chaos.",
    intensity: "Extreme",
  },
  "agent-duel": {
    code: "1V1",
    description: `Face ${DUEL_BOT_NAME}, trained over 65,000 games. One human seat.`,
    intensity: "Self-play",
  },
};

export function LobbyScreen({
  user,
  lobbies,
  selectedLobbyId,
  joining,
  notice,
  scores,
  scoresLoading,
  musicControl,
  onSelectLobby,
  onJoin,
  onLoadScores,
  onLogout,
}: LobbyScreenProps) {
  const selectedLobby = lobbies.find((lobby) => lobby.lobby_id === selectedLobbyId);

  return (
    <main className="lobby-shell">
      <header className="app-header">
        <BrandMark compact />
        <div className="app-header__actions">
          {musicControl}
          <div className="pilot-chip">
            <span className="pilot-chip__avatar">{user.email.slice(0, 1).toUpperCase()}</span>
            <span><small>Pilot</small><strong>{user.email}</strong></span>
          </div>
          <button className="text-button" onClick={onLogout}>Sign out</button>
        </div>
      </header>

      <section className="lobby-intro">
        <div>
          <p className="eyebrow">Match terminal</p>
          <h1>Choose your arena.</h1>
          <p>Every lobby runs the same combat rules. Capacity changes the rhythm.</p>
        </div>
        <div className="network-card">
          <span className="pulse-dot" />
          <div><small>Network status</small><strong>All systems operational</strong></div>
          <span className="mono-label">20 Hz sync</span>
        </div>
      </section>

      {notice && <div className="notice-banner" role="status">{notice}</div>}

      <section className="lobby-layout">
        <div className="arena-selection">
          <div className="section-heading">
            <h2>Available arenas</h2>
            <span>{lobbies.length} online</span>
          </div>
          <div className="lobby-grid" role="radiogroup" aria-label="Select a lobby">
            {lobbies.map((lobby, index) => {
              const detail = LOBBY_DETAILS[lobby.lobby_id] ?? {
                code: `A-${index + 1}`,
                description: "A live Arena Fighter engagement.",
                intensity: "Live",
              };
              const selected = lobby.lobby_id === selectedLobbyId;
              return (
                <button
                  key={lobby.lobby_id}
                  type="button"
                  className={`lobby-card${selected ? " lobby-card--selected" : ""}`}
                  role="radio"
                  aria-checked={selected}
                  onClick={() => onSelectLobby(lobby.lobby_id)}
                >
                  <span className="lobby-card__index">0{index + 1}</span>
                  <div className="lobby-card__signal" aria-hidden="true">
                    <i /><i /><i /><i />
                  </div>
                  <div className="lobby-card__body">
                    <span className="eyebrow">{detail.code} / {detail.intensity}</span>
                    <h3>{lobby.label.replace(/^Lobby \d+ \(|\)$/g, "")}</h3>
                    <p>{detail.description}</p>
                  </div>
                  <div className="lobby-card__footer">
                    <span><strong>{lobby.max_players}</strong> max pilots</span>
                    <span className="lobby-card__select">{selected ? "Selected" : "Select"}</span>
                  </div>
                </button>
              );
            })}
          </div>

          <div className="deployment-bar">
            <div>
              <small>Deployment target</small>
              <strong>{selectedLobby?.label ?? "Select an arena"}</strong>
            </div>
            <div className="deployment-controls">
              <span><kbd>WASD</kbd> move</span>
              <span><kbd>Space</kbd> fire</span>
              <button
                id="playBtn"
                className="button button--primary button--deploy"
                disabled={joining || !selectedLobby}
                onClick={() => void onJoin()}
              >
                {joining ? "Establishing link…" : "Enter arena"} <span aria-hidden="true">↗</span>
              </button>
            </div>
          </div>
        </div>

        <aside className="records-panel">
          <div className="section-heading">
            <div><p className="eyebrow">Personal archive</p><h2>Top rounds</h2></div>
            <button className="icon-button" onClick={() => void onLoadScores()} disabled={scoresLoading} aria-label="Refresh top scores">
              {scoresLoading ? "…" : "↻"}
            </button>
          </div>
          <div className="record-list">
            {scores.length === 0 ? (
              <div className="records-empty">
                <span>◇</span>
                <strong>No rounds archived</strong>
                <p>Finish a round to establish your first score.</p>
              </div>
            ) : scores.map((score, index) => (
              <div className="record-row" key={`${score.run_id}-${score.recorded_at}`}>
                <span className="record-row__rank">{String(index + 1).padStart(2, "0")}</span>
                <span><strong>{score.score > 0 ? `+${score.score}` : score.score}</strong><small>{score.run_id}</small></span>
                <time dateTime={score.recorded_at}>{new Date(score.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</time>
              </div>
            ))}
          </div>
          <button className="button button--quiet button--wide" onClick={() => void onLoadScores()} disabled={scoresLoading}>
            {scoresLoading ? "Reading archive…" : "Refresh archive"}
          </button>
        </aside>
      </section>
    </main>
  );
}
