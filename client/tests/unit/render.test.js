import { describe, expect, it, vi } from "vitest";

import { renderFrame } from "../../lib/render.js";

const buildContext = () => {
  const methods = [
    "save",
    "restore",
    "beginPath",
    "moveTo",
    "lineTo",
    "stroke",
    "clearRect",
    "arc",
    "fill",
    "strokeRect",
  ];
  const ctx = {};
  methods.forEach((name) => {
    ctx[name] = vi.fn();
  });
  return ctx;
};

describe("renderFrame", () => {
  it("renders players and projectiles", () => {
    const canvas = { clientWidth: 800, clientHeight: 600 };
    const ctx = buildContext();
    const state = {
      arenaSize: 2000,
      snapshot: {
        you: { id: "you" },
        players: [
          { id: "you", x: 120, y: 140, is_you: true, gun_angle: Math.PI / 2 },
          { id: "other", x: 340, y: 320, gun_angle: 0 },
        ],
        projectiles: [
          { id: "p1", owner_id: "you", x: 180, y: 200 },
          { id: "p2", owner_id: "other", x: 260, y: 280 },
        ],
      },
    };
    const config = {
      gridStep: 3000,
      playerRadiusWorld: 10,
      gunLengthWorld: 20,
      gunWidth: 3,
      gunColorSelf: "#fff",
      gunColorOther: "#000",
      projectileRadiusWorld: 4,
      projectileColorSelf: "#fff",
      projectileColorOther: "#000",
    };

    renderFrame(canvas, ctx, state, config);

    expect(ctx.arc).toHaveBeenCalledTimes(4);
  });

  it("falls back to snapshot.you when players list is missing", () => {
    const canvas = { clientWidth: 800, clientHeight: 600 };
    const ctx = buildContext();
    const state = {
      arenaSize: 2000,
      snapshot: {
        you: { id: "you", x: 120, y: 140, is_you: true, gun_angle: 0 },
        projectiles: [],
      },
    };

    renderFrame(canvas, ctx, state, { gridStep: 100 });

    expect(ctx.arc).toHaveBeenCalledTimes(1);
    expect(ctx.lineTo).toHaveBeenCalled();
  });
});
