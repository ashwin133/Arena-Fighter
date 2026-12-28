export const directions = [
  "Idle",
  "North",
  "Northeast",
  "East",
  "Southeast",
  "South",
  "Southwest",
  "West",
  "Northwest",
];

export function distribution(probs: number[], direction: number | null = null) {
  const movement = directions.map((_, i) => probs[i] + probs[i + 9]);
  const fire = probs.slice(9).reduce((sum, value) => sum + value, 0);
  if (direction === null) return { movement, fire };
  const mass = movement[direction];
  return { movement, fire: mass === 0 ? null : probs[direction + 9] / mass };
}
