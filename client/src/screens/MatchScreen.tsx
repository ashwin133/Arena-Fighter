import { type ReactNode, useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { attachHitFeedback } from "../audio/hitFeedback";
import { ArenaCanvas } from "../components/ArenaCanvas";
import { BrandMark } from "../components/BrandMark";
import { buildLeaderboardRows } from "../domain/leaderboard";
import { buildRoundOverlay, formatElapsedTime } from "../domain/presentation";
import type { GameSession } from "../game/GameSession";

interface MatchScreenProps {
  session: GameSession;
  musicControl?: ReactNode;
  onExit: () => void;
  onReconnect: () => Promise<void>;
}

const CONNECTION_LABELS = {
  idle: "Offline",
  connecting: "Linking",
  live: "Live",
  closed: "Disconnected",
  error: "Link error",
} as const;

export function MatchScreen({ session, musicControl, onExit, onReconnect }: MatchScreenProps) {
  const [hitSound, setHitSound] = useState(true);
  useEffect(() => attachHitFeedback(session.store, hitSound), [session, hitSound]);
  const state = useSyncExternalStore(session.store.subscribe, session.store.getState);
  const snapshot = state.snapshot;
  const currentPlayerId = state.welcome?.your_id ?? snapshot?.you?.id ?? null;
  const leaderboard = useMemo(
    () => buildLeaderboardRows(snapshot?.players, currentPlayerId),
    [snapshot?.players, currentPlayerId],
  );
  const overlay = useMemo(
    () => buildRoundOverlay(snapshot, currentPlayerId),
    [snapshot, currentPlayerId],
  );
  const currentPlayer = snapshot?.players.find((player) => player.id === currentPlayerId);
  const playerCount = snapshot?.players.length ?? 0;
  const maxPlayers = snapshot?.max_players ?? state.welcome?.max_players ?? state.run?.max_players ?? 0;
  const lobbyId = snapshot?.lobby_id ?? state.welcome?.lobby_id ?? state.run?.lobby_id ?? "--";
  const connectionLabel = CONNECTION_LABELS[state.connection];

  const toggleFullscreen = async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  };

  return (
    <main className="match-shell">
      <header className="match-header">
        <BrandMark compact />
        <div className="match-header__telemetry">
          <div><small>Arena</small><strong>{lobbyId === "agent-duel" ? "Agent Duel" : lobbyId}</strong></div>
          <span className="telemetry-rule" />
          <div><small>Round</small><strong>{snapshot?.round ?? "—"}</strong></div>
          <span className="telemetry-rule" />
          <div><small>Elapsed</small><strong>{formatElapsedTime(snapshot?.round_elapsed_seconds ?? 0)}</strong></div>
        </div>
        <div className="match-header__actions">
          {musicControl}
          <span id="wsState" className={`connection-badge connection-badge--${state.connection}`}>
            <i /> {connectionLabel}
          </span>
          <button className="icon-button icon-button--match" onClick={() => void toggleFullscreen()} aria-label="Toggle fullscreen">⛶</button>
          <button id="disconnectBtn" className="text-button text-button--match" onClick={onExit}>Leave arena</button>
        </div>
      </header>

      <section className="match-layout">
        <div className="arena-stage">
          <ArenaCanvas source={session.store} label="Live Arena Fighter match" />

          <div className="arena-corner arena-corner--top-left" aria-hidden="true" />
          <div className="arena-corner arena-corner--top-right" aria-hidden="true" />
          <div className="arena-corner arena-corner--bottom-left" aria-hidden="true" />
          <div className="arena-corner arena-corner--bottom-right" aria-hidden="true" />

          <div className="arena-status-strip">
            <span className={`phase-indicator phase-indicator--${snapshot?.phase ?? "waiting"}`}>
              {snapshot?.phase?.replace("_", " ") ?? "synchronising"}
            </span>
            <span>{playerCount}/{maxPlayers || "—"} pilots</span>
            <span id="runId">Run {state.run?.run_id ?? "—"}</span>
          </div>

          <div className="controls-float" aria-label="Controls">
            <span><kbd>W</kbd><span><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd></span></span>
            <div><strong>Move</strong><small>Read the crossfire</small></div>
            <i />
            <kbd className="space-key">Space</kbd>
            <div><strong>Fire</strong><small>Time the rotation</small></div>
          </div>

          {overlay.visible && (
            <div className="round-modal" role="dialog" aria-modal="true" aria-labelledby="round-title">
              <div className="round-modal__halo" aria-hidden="true" />
              <p className="eyebrow">{overlay.eyebrow}</p>
              <h2 id="round-title">{overlay.title}</h2>
              <p>{overlay.subtitle}</p>
              {overlay.standings && overlay.standings.length > 0 && (
                <div className="round-standings">
                  {overlay.standings.map((entry) => (
                    <div key={`${entry.rank}-${entry.id}`}>
                      <span>{String(entry.rank).padStart(2, "0")}</span>
                      <strong>{entry.id}</strong>
                      <b>{entry.score > 0 ? `+${entry.score}` : entry.score}</b>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {state.connection !== "live" && (
            <div className="connection-overlay" role="status" aria-live="polite">
              <div className="connection-loader" aria-hidden="true"><span /><span /><span /></div>
              <p className="eyebrow">Arena link</p>
              <h2>{state.connection === "connecting" ? "Synchronising simulation" : "Connection interrupted"}</h2>
              <p>{state.error ?? (state.connection === "connecting" ? "Authenticating your pilot and reserving a slot…" : "The arena is no longer responding.")}</p>
              {state.connection !== "connecting" && (
                <div className="connection-overlay__actions">
                  <button className="button button--primary" onClick={() => void onReconnect()}>Reconnect</button>
                  <button className="button button--quiet" onClick={onExit}>Return to lobbies</button>
                </div>
              )}
            </div>
          )}
        </div>

        <aside className="match-sidebar">
          <section className="score-card score-card--you">
            <div className="score-card__head">
              <div><p className="eyebrow">Your signal</p><h2>Current score</h2></div>
              <span className="player-signal"><i /><i /><i /></span>
            </div>
            <strong className="hero-score">{currentPlayer?.score ?? 0}</strong>
            <div className="score-card__meta"><span>Rank</span><b>#{leaderboard.find((row) => row.isYou)?.rank ?? "—"}</b></div>
            <div className="score-card__meta">
              <span>Hit sound</span>
              <button
                className="text-button hit-sound"
                aria-label="Hit sound"
                aria-pressed={hitSound}
                onClick={() => setHitSound(!hitSound)}
              >{hitSound ? "On" : "Off"}</button>
            </div>
          </section>

          <section className="leaderboard-card">
            <div className="score-card__head">
              <div><p className="eyebrow">Live standings</p><h2>Leaderboard</h2></div>
              <span className="live-label"><i /> Live</span>
            </div>
            <div className="leaderboard-list">
              {leaderboard.length === 0 ? (
                <div className="leaderboard-empty">Awaiting player telemetry…</div>
              ) : leaderboard.map((row) => (
                <div className={`leaderboard-row${row.isYou ? " leaderboard-row--you" : ""}`} key={row.id}>
                  <span className="leaderboard-row__rank">{String(row.rank).padStart(2, "0")}</span>
                  <span className="leaderboard-row__avatar">{row.label.slice(0, 1).toUpperCase()}</span>
                  <span className="leaderboard-row__name"><strong>{lobbyId === "agent-duel" && !row.isYou ? "Agent 65K" : row.label}</strong><small>{row.isYou ? "Current pilot" : "Arena pilot"}</small></span>
                  <b>{row.score > 0 ? `+${row.score}` : row.score}</b>
                </div>
              ))}
            </div>
          </section>

          <section className="round-card">
            <div><span>Round state</span><strong>{snapshot?.phase?.replace("_", " ") ?? "Waiting"}</strong></div>
            <div><span>Simulation</span><strong>{state.welcome?.tick_hz ?? 60} Hz</strong></div>
            <div><span>Snapshots</span><strong>{state.welcome?.snapshot_hz ?? 20} Hz</strong></div>
          </section>
        </aside>
      </section>
    </main>
  );
}
