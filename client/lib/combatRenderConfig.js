const isFiniteNumber = (value) => typeof value === "number" && Number.isFinite(value);

export { isFiniteNumber };

export const applyCombatRenderConfig = (renderConfig, combat) => {
  if (!combat) {
    return renderConfig;
  }
  const nextRenderConfig = { ...renderConfig };
  if (isFiniteNumber(combat.player_radius)) {
    nextRenderConfig.playerRadiusWorld = combat.player_radius;
  }
  if (isFiniteNumber(combat.gun_barrel_length)) {
    nextRenderConfig.gunLengthWorld = combat.gun_barrel_length;
  }
  if (isFiniteNumber(combat.projectile_radius)) {
    nextRenderConfig.projectileRadiusWorld = combat.projectile_radius;
  }
  return nextRenderConfig;
};
