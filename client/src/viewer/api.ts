import { z } from "zod";
import { snapshotMessageSchema } from "../protocol/schemas";

export const runs = z.array(z.object({ run_id: z.string(), created_at: z.string() }));
export const context = z.object({
  mode: z.enum(["training", "evaluation"]),
  episode_idx: z.int().nonnegative(),
  evaluation_idx: z.int().nonnegative().nullable(),
  is_final: z.boolean(),
});
const simulation = z.object({
  tick_hz: z.number().positive(),
  arena: z.object({ width: z.number().positive(), height: z.number().positive() }),
  combat: snapshotMessageSchema.shape.combat,
  round: z.object({ round_length_seconds: z.number() }),
});
export type Simulation = z.infer<typeof simulation>;
export const indexSchema = z.object({
  complete: z.boolean(),
  manifest: z.object({
    live: z.boolean(),
    run_id: z.string(),
    arena: z.object({
      simulation,
      max_opponents: z.int(),
      dodge: z.object({
        aim_std_degrees: z.number(),
        gamma: z.number().optional(),
        homing: z.boolean().optional(),
        spawn_interval: z.number().nullish(),
      }).nullish(),
    }),
    algorithm: z.object({ gamma: z.number(), num_episodes: z.int() }),
  }),
  episodes: z.array(z.object({ key: z.string(), context })),
});
export type RunIndex = z.infer<typeof indexSchema>;
export const visualFrame = snapshotMessageSchema.pick({
  tick: true,
  elapsed_seconds: true,
  phase: true,
  players: true,
  projectiles: true,
});
export const step = z.object({
  action: z.int().min(0).max(17),
  reward: z.number(),
  decision: z
    .object({
      observation: z.array(z.number()),
      probs: z
        .array(z.number().min(0).max(1))
        .length(18)
        .refine((values) => Math.abs(values.reduce((sum, p) => sum + p, 0) - 1) < 0.0001),
    })
    .nullish(),
});
export const episodeSchema = z
  .object({
    context,
    frames: z.array(visualFrame).min(1),
    steps: z.array(step),
    terminated: z.boolean(),
    truncated: z.boolean(),
  })
  .refine(
    (game) =>
      game.frames.length === game.steps.length + 1 &&
      game.frames.every((frame, i) => frame.tick === i),
  );
export type Episode = z.infer<typeof episodeSchema>;

export function asSnapshot(frame: z.infer<typeof visualFrame>, config: Simulation) {
  return {
    ...frame,
    type: "snapshot" as const,
    round: 1,
    lobby_id: null,
    max_players: null,
    phase_remaining_seconds: Math.max(0, config.round.round_length_seconds - frame.elapsed_seconds),
    round_elapsed_seconds: frame.elapsed_seconds,
    combat: config.combat,
    last_completed_round: null,
    last_round_top_players: [],
    you: frame.players.find((player) => player.is_you) ?? null,
  };
}

export function label(id: Episode["context"]) {
  const number = id.episode_idx + 1;
  if (id.mode === "training") return "Episode " + number;
  return (id.is_final ? "Final " : "Eval ") + number + " · " + ((id.evaluation_idx ?? 0) + 1);
}

export async function read<T>(path: string, schema: z.ZodType<T>, signal: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal, cache: "no-store" });
  if (!response.ok) throw new Error("Could not read recording (HTTP " + response.status + ").");
  const parsed = schema.safeParse(await response.json());
  if (!parsed.success) throw new Error("Unexpected recording format.");
  return parsed.data;
}
