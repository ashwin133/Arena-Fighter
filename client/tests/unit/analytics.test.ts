import { expect, it } from "vitest";
import { rewards } from "../../src/viewer/analytics";

it("aligns immediate, cumulative and discounted future rewards to frames", () => {
  const timeline = rewards([1, 0, -2, 4], 0.5);
  expect(timeline.total).toEqual([0, 1, 1, -1, 3]);
  expect(timeline.future).toEqual([1, 0, 0, 4, 0]);
  expect(timeline.events).toEqual([1, 3, 4]);
});
