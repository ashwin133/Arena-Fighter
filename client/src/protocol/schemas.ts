import { z } from "zod";

export const userSchema = z.object({
  id: z.string(),
  email: z.string().email(),
  created_at: z.string(),
});

export const authResponseSchema = z.object({
  access_token: z.string().min(1),
  token_type: z.string(),
  user: userSchema,
});

export const lobbyInfoSchema = z.object({
  lobby_id: z.string().min(1),
  label: z.string().min(1),
  max_players: z.number().int().positive(),
});

export const lobbyListResponseSchema = z.object({
  lobbies: z.array(lobbyInfoSchema),
});

export const runResponseSchema = z.object({
  run_id: z.string().min(1),
  lobby_id: z.string().min(1),
  max_players: z.number().int().positive(),
  ws_path: z.string().min(1),
  game_token: z.string().min(1),
  expires_in: z.number().int().positive(),
});

export const scoreHistoryResponseSchema = z.object({
  scores: z.array(
    z.object({
      run_id: z.string(),
      score: z.number().int(),
      recorded_at: z.string(),
    }),
  ),
});

const combatConfigSchema = z.object({
  player_radius: z.number().finite().positive(),
  gun_barrel_length: z.number().finite().nonnegative(),
  projectile_radius: z.number().finite().positive(),
});

const playerSchema = z.object({
  id: z.string(),
  x: z.number().finite(),
  y: z.number().finite(),
  is_you: z.boolean().default(false),
  hit_count: z.number().int().nonnegative().default(0),
  scoring_hits: z.number().int().nonnegative().optional(),
  cooldown_seconds: z.number().finite().nonnegative().default(0),
  frozen: z.boolean().default(false),
  freeze_fraction: z.number().min(0).max(1).optional(),
  gun_angle: z.number().finite().default(0),
  score: z.number().int().default(0),
});

const projectileSchema = z.object({
  id: z.string(),
  owner_id: z.string(),
  x: z.number().finite(),
  y: z.number().finite(),
  vx: z.number().finite(),
  vy: z.number().finite(),
});

const standingSchema = z.object({
  rank: z.number().int().positive(),
  id: z.string(),
  score: z.number().int(),
});

export const welcomeMessageSchema = z.object({
  type: z.literal("welcome"),
  your_id: z.string(),
  lobby_id: z.string(),
  max_players: z.number().int().positive(),
  tick_hz: z.number().int().positive(),
  snapshot_hz: z.number().int().positive(),
  combat: combatConfigSchema,
});

export const snapshotMessageSchema = z.object({
  type: z.literal("snapshot"),
  lobby_id: z.string().nullable().default(null),
  max_players: z.number().int().positive().nullable().default(null),
  tick: z.number().int().nonnegative(),
  round: z.number().int().positive(),
  phase: z.enum(["waiting", "active", "round_end", "countdown"]),
  phase_remaining_seconds: z.number().finite().nonnegative(),
  elapsed_seconds: z.number().finite().nonnegative(),
  round_elapsed_seconds: z.number().finite().nonnegative(),
  last_completed_round: z.number().int().positive().nullable().default(null),
  last_round_top_players: z.array(standingSchema).default([]),
  you: playerSchema.nullable(),
  players: z.array(playerSchema),
  projectiles: z.array(projectileSchema).default([]),
  combat: combatConfigSchema,
});

export const serverMessageSchema = z.discriminatedUnion("type", [
  welcomeMessageSchema,
  snapshotMessageSchema,
]);
