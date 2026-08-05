import { describe, expect, it } from "vitest";

import { applyCombatConfig, DEFAULT_RENDER_CONFIG } from "../../src/game/renderConfig";

describe("authoritative render sizing", () => {
  it("keeps defaults before a combat payload arrives", () => {
    expect(applyCombatConfig(DEFAULT_RENDER_CONFIG, null)).toBe(DEFAULT_RENDER_CONFIG);
  });

  it("applies server-provided world sizes", () => {
    expect(
      applyCombatConfig(DEFAULT_RENDER_CONFIG, {
        player_radius: 22,
        gun_barrel_length: 48,
        projectile_radius: 3,
      }),
    ).toMatchObject({ playerRadius: 22, gunLength: 48, projectileRadius: 3 });
  });
});
