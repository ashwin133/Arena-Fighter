import { describe, expect, it } from "vitest";

import {
  applyCombatRenderConfig,
  isFiniteNumber,
} from "../../lib/combatRenderConfig.js";

describe("isFiniteNumber", () => {
  it("returns true only for finite numbers", () => {
    expect(isFiniteNumber(1)).toBe(true);
    expect(isFiniteNumber(Number.POSITIVE_INFINITY)).toBe(false);
    expect(isFiniteNumber("1")).toBe(false);
    expect(isFiniteNumber(undefined)).toBe(false);
  });
});

describe("applyCombatRenderConfig", () => {
  it("returns original config when combat payload is missing", () => {
    const config = { playerRadiusWorld: 10, gunLengthWorld: 20, projectileRadiusWorld: 4 };
    expect(applyCombatRenderConfig(config, null)).toBe(config);
  });

  it("applies finite combat sizing values", () => {
    const config = { playerRadiusWorld: 10, gunLengthWorld: 20, projectileRadiusWorld: 4 };
    const combat = {
      player_radius: 30,
      gun_barrel_length: 40,
      projectile_radius: 5,
    };

    const next = applyCombatRenderConfig(config, combat);

    expect(next).toEqual({
      playerRadiusWorld: 30,
      gunLengthWorld: 40,
      projectileRadiusWorld: 5,
    });
    expect(next).not.toBe(config);
  });

  it("ignores non-finite combat sizing values", () => {
    const config = { playerRadiusWorld: 10, gunLengthWorld: 20, projectileRadiusWorld: 4 };
    const combat = {
      player_radius: Number.POSITIVE_INFINITY,
      gun_barrel_length: undefined,
      projectile_radius: 6,
    };

    const next = applyCombatRenderConfig(config, combat);

    expect(next).toEqual({
      playerRadiusWorld: 10,
      gunLengthWorld: 20,
      projectileRadiusWorld: 6,
    });
  });
});
