import { expect, it } from "vitest";
import { Replay } from "../../src/viewer/Replay";
import { snapshotMessageSchema } from "../../src/protocol/schemas";

function frame(tick: number) {
  return snapshotMessageSchema.parse({
    type: "snapshot",
    round: 1,
    tick,
    phase: "active",
    elapsed_seconds: tick / 10,
    phase_remaining_seconds: 1,
    round_elapsed_seconds: tick / 10,
    you: null,
    players: [{ id: "bot", x: tick, y: 1, hit_count: tick >= 2 ? 1 : 0 }],
    combat: { player_radius: 1, gun_barrel_length: 1, projectile_radius: 1 },
  });
}

it("uses playback time for interpolation, hit history, speed and reverse seeks", () => {
  const replay = new Replay([0, 1, 2, 3].map(frame), 10);
  replay.setSpeed(2, 0);
  replay.play(10);
  expect(replay.getFrame(85).snapshot.alpha).toBeCloseTo(0.5);
  replay.pause(110);
  expect(replay.getFrame(900).timeMs).toBe(200);
  expect(replay.getFrame(900).snapshot.hits.get("bot")).toBe(200);
  replay.seek(1);
  expect(replay.getFrame(920).snapshot.hits.size).toBe(0);
  expect(replay.getFrame(920).snapshot.current?.tick).toBe(1);
  replay.play(1000);
  expect(replay.getFrame(1500).snapshot.current?.tick).toBe(3);
  expect(replay.playing).toBe(false);
  replay.play(1600);
  expect(replay.getFrame(1600).timeMs).toBe(0);
});

it("draws trails only from the displayed episode's past", () => {
  const replay = new Replay([0, 1, 2, 3].map(frame), 10);
  replay.seek(3);
  replay.seek(1);
  const view = replay.getFrame(100).snapshot;
  expect(view.trail?.map((item) => item.tick)).toEqual([0, 1]);
  expect(view.selfLabel).toBe("AGENT");
  replay.toggleTrails();
  expect(replay.getFrame(110).snapshot.trail).toBeUndefined();
});
