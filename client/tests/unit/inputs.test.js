import { describe, expect, it } from "vitest";

import { computeFirePressed, computeMoveVector } from "../../lib/inputs.js";

const setFrom = (keys) => new Set(keys);

describe("computeMoveVector", () => {
  it("returns zero vector when no keys are pressed", () => {
    const move = computeMoveVector(setFrom([]));
    expect(move).toEqual({ x: 0, y: 0 });
  });

  it("normalizes diagonal movement", () => {
    const move = computeMoveVector(setFrom(["KeyW", "KeyD"]));
    expect(move.x).toBeCloseTo(Math.SQRT1_2, 5);
    expect(move.y).toBeCloseTo(-Math.SQRT1_2, 5);
  });

  it("cancels opposite directions", () => {
    const move = computeMoveVector(setFrom(["KeyA", "KeyD", "ArrowUp", "ArrowDown"]));
    expect(move).toEqual({ x: 0, y: 0 });
  });
});

describe("computeFirePressed", () => {
  it("returns true when space is pressed", () => {
    const fire = computeFirePressed(setFrom(["Space"]));
    expect(fire).toBe(true);
  });

  it("returns false when space is not pressed", () => {
    const fire = computeFirePressed(setFrom(["KeyW"]));
    expect(fire).toBe(false);
  });
});
