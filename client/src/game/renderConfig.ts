import type { CombatConfigPayload } from "../protocol/types";

export interface RenderConfig {
  arenaSize: number;
  gridStep: number;
  playerRadius: number;
  gunLength: number;
  projectileRadius: number;
}

export const DEFAULT_RENDER_CONFIG: RenderConfig = {
  arenaSize: 2000,
  gridStep: 100,
  playerRadius: 30,
  gunLength: 60,
  projectileRadius: 4,
};

export function applyCombatConfig(
  config: RenderConfig,
  combat: CombatConfigPayload | null | undefined,
): RenderConfig {
  if (!combat) return config;
  return {
    ...config,
    playerRadius: combat.player_radius,
    gunLength: combat.gun_barrel_length,
    projectileRadius: combat.projectile_radius,
  };
}
