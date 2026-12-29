import { useCallback, useEffect, useMemo, useState } from "react";

import { api } from "./api/client";
import { useArenaMusic } from "./audio/useArenaMusic";
import { MusicControl } from "./components/MusicControl";
import { GameSession } from "./game/GameSession";
import type { LobbyInfo, ScoreHistoryItem, User } from "./protocol/types";
import { LobbyScreen } from "./screens/LobbyScreen";
import { MatchScreen } from "./screens/MatchScreen";
import { WelcomeScreen } from "./screens/WelcomeScreen";

type Screen = "welcome" | "lobby" | "match";

const FALLBACK_LOBBIES: LobbyInfo[] = [
  { lobby_id: "lobby-1", label: "Lobby 1 (Duel Grounds)", max_players: 4 },
  { lobby_id: "lobby-2", label: "Lobby 2 (Skirmish)", max_players: 8 },
  { lobby_id: "lobby-3", label: "Lobby 3 (Mayhem)", max_players: 12 },
  { lobby_id: "agent-duel", label: "Agent Duel", max_players: 2 },
];

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something unexpected happened.";
}

export default function App() {
  const session = useMemo(() => new GameSession(), []);
  const [screen, setScreen] = useState<Screen>("welcome");
  const music = useArenaMusic({ scene: screen });
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [lobbies, setLobbies] = useState<LobbyInfo[]>(FALLBACK_LOBBIES);
  const [selectedLobbyId, setSelectedLobbyId] = useState(FALLBACK_LOBBIES[0].lobby_id);
  const [joining, setJoining] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [scores, setScores] = useState<ScoreHistoryItem[]>([]);
  const [scoresLoading, setScoresLoading] = useState(false);

  useEffect(() => {
    let active = true;
    api.listLobbies()
      .then(({ lobbies: available }) => {
        if (!active || available.length === 0) return;
        setLobbies(available);
        setSelectedLobbyId((current) =>
          available.some((lobby) => lobby.lobby_id === current)
            ? current
            : available[0].lobby_id,
        );
      })
      .catch(() => {
        if (active) setNotice("Live lobby directory unavailable. Showing known arenas.");
      });
    return () => {
      active = false;
      session.dispose();
    };
  }, [session]);

  const loadScores = useCallback(async (accessToken = token) => {
    if (!accessToken) return;
    setScoresLoading(true);
    try {
      const response = await api.scoreHistory(accessToken);
      setScores(response.scores);
    } catch (error) {
      setNotice(errorMessage(error));
    } finally {
      setScoresLoading(false);
    }
  }, [token]);

  const authenticate = async (
    mode: "login" | "register",
    email: string,
    password: string,
  ) => {
    if (!email || !password) {
      setAuthError("Enter both your email and access phrase.");
      return;
    }
    setAuthBusy(true);
    setAuthError(null);
    try {
      const response = await api.authenticate(mode, email, password);
      setToken(response.access_token);
      setUser(response.user);
      setScreen("lobby");
      setNotice(null);
      void loadScores(response.access_token);
    } catch (error) {
      setAuthError(errorMessage(error));
    } finally {
      setAuthBusy(false);
    }
  };

  const joinArena = useCallback(async () => {
    if (!token) return;
    setJoining(true);
    setNotice(null);
    try {
      const run = await api.createRun(token, selectedLobbyId);
      setScreen("match");
      session.connect(run);
    } catch (error) {
      setNotice(errorMessage(error));
      setScreen("lobby");
    } finally {
      setJoining(false);
    }
  }, [selectedLobbyId, session, token]);

  const exitArena = () => {
    session.disconnect();
    setScreen("lobby");
  };

  const logout = () => {
    session.disconnect();
    setToken(null);
    setUser(null);
    setScores([]);
    setAuthError(null);
    setScreen("welcome");
  };

  const musicControl = <MusicControl status={music.status} onToggle={music.toggle} />;

  if (screen === "welcome" || !user || !token) {
    return (
      <WelcomeScreen
        busy={authBusy}
        error={authError}
        musicControl={musicControl}
        onAuthenticate={authenticate}
      />
    );
  }

  if (screen === "match") {
    return (
      <MatchScreen
        session={session}
        musicControl={musicControl}
        onExit={exitArena}
        onReconnect={joinArena}
      />
    );
  }

  return (
    <LobbyScreen
      user={user}
      lobbies={lobbies}
      selectedLobbyId={selectedLobbyId}
      joining={joining}
      notice={notice}
      scores={scores}
      scoresLoading={scoresLoading}
      musicControl={musicControl}
      onSelectLobby={setSelectedLobbyId}
      onJoin={joinArena}
      onLoadScores={() => loadScores()}
      onLogout={logout}
    />
  );
}
