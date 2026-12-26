export type RoundPhase = "waiting" | "active" | "round_end" | "countdown";

export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface LobbyInfo {
  lobby_id: string;
  label: string;
  max_players: number;
}

export interface LobbyListResponse {
  lobbies: LobbyInfo[];
}

export interface RunResponse {
  run_id: string;
  lobby_id: string;
  max_players: number;
  ws_path: string;
  game_token: string;
  expires_in: number;
}

export interface ScoreHistoryItem {
  run_id: string;
  score: number;
  recorded_at: string;
}

export interface ScoreHistoryResponse {
  scores: ScoreHistoryItem[];
}

export interface CombatConfigPayload {
  player_radius: number;
  gun_barrel_length: number;
  projectile_radius: number;
}

export interface WelcomeMessage {
  type: "welcome";
  your_id: string;
  lobby_id: string;
  max_players: number;
  tick_hz: number;
  snapshot_hz: number;
  combat: CombatConfigPayload;
}

export interface SnapshotPlayer {
  id: string;
  x: number;
  y: number;
  is_you: boolean;
  gun_angle: number;
  hit_count?: number;
  scoring_hits?: number;
  cooldown_seconds?: number;
  frozen?: boolean;
  freeze_fraction?: number;
  score: number;
}

export interface SnapshotProjectile {
  id: string;
  owner_id: string;
  x: number;
  y: number;
  vx: number;
  vy: number;
}

export interface RoundStanding {
  rank: number;
  id: string;
  score: number;
}

export interface SnapshotMessage {
  type: "snapshot";
  lobby_id: string | null;
  max_players: number | null;
  tick: number;
  round: number;
  phase: RoundPhase;
  phase_remaining_seconds: number;
  elapsed_seconds: number;
  round_elapsed_seconds: number;
  last_completed_round: number | null;
  last_round_top_players: RoundStanding[];
  you: SnapshotPlayer | null;
  players: SnapshotPlayer[];
  projectiles: SnapshotProjectile[];
  combat: CombatConfigPayload;
}

export type ServerMessage = WelcomeMessage | SnapshotMessage;

export interface HelloMessage {
  type: "hello";
  run_id: string;
  token: string;
}

export interface InputMessage {
  type: "input";
  seq: number;
  move: { x: number; y: number };
  fire: boolean;
}
