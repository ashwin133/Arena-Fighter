import { describe, expect, it } from "vitest";

import {
  computeFirePressed,
  computeMoveVector,
  shouldPreventGameplayScroll,
} from "../../src/domain/inputs";

describe("gameplay input", () => {
  it("normalizes diagonal movement", () => {
    const move = computeMoveVector(new Set(["KeyW", "KeyD"]));
    expect(move.x).toBeCloseTo(Math.SQRT1_2, 5);
    expect(move.y).toBeCloseTo(-Math.SQRT1_2, 5);
  });

  it("cancels opposing directions", () => {
    expect(computeMoveVector(new Set(["KeyA", "KeyD", "KeyW", "KeyS"]))).toEqual({
      x: 0,
      y: 0,
    });
  });

  it("maps space to fire", () => {
    expect(computeFirePressed(new Set(["Space"]))).toBe(true);
    expect(computeFirePressed(new Set(["KeyW"]))).toBe(false);
  });

  it("prevents gameplay scroll except while editing or using shortcuts", () => {
    expect(shouldPreventGameplayScroll({ code: "Space" })).toBe(true);
    expect(shouldPreventGameplayScroll({ code: "ArrowDown", isEditingTarget: true })).toBe(false);
    expect(shouldPreventGameplayScroll({ code: "Space", metaKey: true })).toBe(false);
  });
});
