import { z } from "zod";

export const metrics = z.array(
  z.union([
    z.object({
      episode: z.int(),
      total_reward: z.number(),
      steps: z.int(),
      loss: z.number().nullable(),
      entropy: z.number().nullable(),
    }),
    z.object({
      episode: z.int(),
      mean_reward: z.number(),
      std_reward: z.number(),
      n_episodes: z.int(),
      is_final: z.boolean(),
    }),
  ]),
);
export type Metrics = z.infer<typeof metrics>;

export function rewards(values: number[], gamma: number) {
  const total = [0];
  const events: number[] = [];
  const future: number[] = Array(values.length + 1).fill(0);
  values.forEach((value, i) => {
    total.push(total[i] + value);
    if (value !== 0) events.push(i + 1);
  });
  for (let i = values.length - 1; i >= 0; i--) {
    future[i] = values[i] + gamma * future[i + 1];
  }
  return { total, events, future };
}

export function line(values: (number | null)[]) {
  const numbers = values.filter((value) => value !== null);
  const low = numbers.reduce((a, b) => Math.min(a, b), Infinity);
  const high = numbers.reduce((a, b) => Math.max(a, b), -Infinity);
  const path = values
    .map((value, i) => {
      if (value === null) return "";
      const x = (100 * i) / Math.max(1, values.length - 1);
      const y = high === low ? 20 : 38 - (36 * (value - low)) / (high - low);
      const command = i === 0 || values[i - 1] === null ? "M" : "L";
      return command + x.toFixed(3) + " " + y.toFixed(2);
    })
    .join(" ");
  return { low, high, path };
}
