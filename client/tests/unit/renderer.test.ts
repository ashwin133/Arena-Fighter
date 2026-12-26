import { describe, expect, it, vi } from "vitest";

import { renderArena } from "../../src/game/renderer";
import { snapshotMessageSchema } from "../../src/protocol/schemas";

// Record only stroked circles, preserving the styles active at stroke time.
// Filled glows, the background grid and gun barrels are unrelated to the rings.
function recordingCanvas() {
  type Arc = { x: number; y: number; radius: number; start: number; end: number };
  type Style = { strokeStyle: string; dash: number[] };
  const circles: (Arc & Style)[] = [];
  const stack: Style[] = [];
  let arc: Arc | undefined;
  const gradient = () => ({ addColorStop: vi.fn() });
  const context = {
    strokeStyle: "",
    dash: [] as number[],
    save() { stack.push({ strokeStyle: this.strokeStyle, dash: this.dash }); },
    restore() { Object.assign(this, stack.pop()); },
    setLineDash(dash: number[]) { this.dash = dash; },
    beginPath() { arc = undefined; },
    arc(x: number, y: number, radius: number, start: number, end: number) {
      arc = { x, y, radius, start, end };
    },
    stroke() {
      if (arc) circles.push({ ...arc, strokeStyle: this.strokeStyle, dash: this.dash });
    },
    createLinearGradient: gradient, createRadialGradient: gradient,
    setTransform: vi.fn(), clearRect: vi.fn(), fillRect: vi.fn(), strokeRect: vi.fn(),
    rect: vi.fn(), clip: vi.fn(), moveTo: vi.fn(), lineTo: vi.fn(), fill: vi.fn(),
    measureText: () => ({ width: 30 }), fillText: vi.fn(),
  };
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1000;
  Object.defineProperty(canvas, "getContext", { value: () => context });
  return { canvas, circles, labels: context.fillText };
}

const turn = 2 * Math.PI;
const top = -Math.PI / 2;

describe.each([
  { isYou: true, label: "YOU" },
  { isYou: false, label: "rival" },
])("hit rings for $label", ({ isYou, label }) => {
  function render(fraction: number, cooldown: number, reducedMotion = false) {
    const { canvas, circles, labels } = recordingCanvas();
    const current = snapshotMessageSchema.parse({
      type: "snapshot", tick: 1, round: 1, phase: "active", phase_remaining_seconds: 60,
      elapsed_seconds: 0, round_elapsed_seconds: 0, you: null,
      combat: { player_radius: 30, gun_barrel_length: 60, projectile_radius: 4 },
      players: [{
        id: "rival", is_you: isYou, x: 800, y: 1200, frozen: fraction > 0,
        freeze_fraction: fraction, cooldown_seconds: cooldown,
      }],
    });
    renderArena(canvas, { current, previous: null, welcome: null, alpha: 1, hits: new Map() },
      1000, reducedMotion);

    expect(labels.mock.calls.map(([text]) => text)).toEqual([label]);
    // At half scale the fighter has a 15px body, with its ring 4px outside.
    expect(circles[0]).toMatchObject({ x: 400, y: 600, radius: 15 });
    return circles.slice(1);
  }

  it.each([1, 0.5, 0.25])("draws a solid red arc with %s of the freeze left", (fraction) => {
    expect(render(fraction, 1 + 2 * fraction)).toEqual([{
      x: 400, y: 600, radius: 19, strokeStyle: "#ff384f", dash: [],
      start: top, end: top + turn * fraction,
    }]);
  });

  it.each([1, 1 / 60])("shows only dashed amber with %s seconds of recovery left", (seconds) => {
    expect(render(0, seconds)).toEqual([{
      x: 400, y: 600, radius: 19, strokeStyle: "#ffcf81", dash: [4, 3],
      start: 0, end: turn,
    }]);
  });

  it("removes both rings when recovery ends", () => {
    expect(render(0, 0)).toEqual([]);
  });

  it("keeps both recovery cues available with reduced motion", () => {
    expect(render(0.5, 2, true)).toEqual(render(0.5, 2));
    expect(render(0, 1, true)).toEqual(render(0, 1));
  });
});
