import { expect, it } from "vitest";
import { distribution } from "../../src/viewer/policy";

it("marginalises 18 joint actions and conditions fire on a selected direction", () => {
  const probs = Array(18).fill(0);
  probs[5] = 0.15;
  probs[14] = 0.3;
  probs[0] = 0.24;
  probs[9] = 0.31;
  expect(distribution(probs).movement[5]).toBeCloseTo(0.45);
  expect(distribution(probs).fire).toBeCloseTo(0.61);
  expect(distribution(probs, 5).fire).toBeCloseTo(2 / 3);
  expect(distribution(probs, 1).fire).toBeNull();
});
