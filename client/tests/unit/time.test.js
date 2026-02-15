import { describe, expect, it } from "vitest";

import {
  formatElapsedTime,
  resolveSnapshotElapsedSeconds,
} from "../../lib/time.js";

describe("formatElapsedTime", () => {
  it("formats seconds as mm:ss", () => {
    expect(formatElapsedTime(0)).toBe("00:00");
    expect(formatElapsedTime(5.9)).toBe("00:05");
    expect(formatElapsedTime(125.9)).toBe("02:05");
  });

  it("clamps negative values to 00:00", () => {
    expect(formatElapsedTime(-10)).toBe("00:00");
  });
});

describe("resolveSnapshotElapsedSeconds", () => {
  it("prefers round_elapsed_seconds when present", () => {
    const elapsed = resolveSnapshotElapsedSeconds(
      { round_elapsed_seconds: 12.3, tick: 999 },
      60
    );
    expect(elapsed).toBe(12.3);
  });

  it("falls back to tick/tickHz when round_elapsed_seconds missing", () => {
    const elapsed = resolveSnapshotElapsedSeconds({ tick: 120 }, 60);
    expect(elapsed).toBe(2);
  });

  it("guards against invalid tickHz and missing tick", () => {
    expect(resolveSnapshotElapsedSeconds({}, 0)).toBe(0);
  });
});
