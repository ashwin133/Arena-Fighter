import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { MusicEngine, MusicScene } from "../../src/audio/ArenaMusic";
import { useArenaMusic } from "../../src/audio/useArenaMusic";
import { MusicControl } from "../../src/components/MusicControl";

function buildEngine(): MusicEngine {
  return {
    start: vi.fn(async () => undefined),
    stop: vi.fn(async () => undefined),
    suspend: vi.fn(async () => undefined),
    resume: vi.fn(async () => undefined),
    setScene: vi.fn(),
    dispose: vi.fn(),
  };
}

function MusicHarness({
  engine,
  scene = "welcome",
}: {
  engine: MusicEngine;
  scene?: MusicScene;
}) {
  const music = useArenaMusic({
    createEngine: () => engine,
    isSupported: () => true,
    scene,
  });
  return <MusicControl status={music.status} onToggle={music.toggle} />;
}

describe("arena music controls", () => {
  it("starts and stops the soundtrack from an accessible toggle", async () => {
    const engine = buildEngine();
    render(<MusicHarness engine={engine} />);

    const startButton = screen.getByRole("button", { name: "Turn soundtrack on" });
    expect(startButton).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(startButton);

    const stopButton = await screen.findByRole("button", { name: "Turn soundtrack off" });
    expect(engine.start).toHaveBeenCalledOnce();
    expect(stopButton).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(stopButton);

    await waitFor(() => {
      expect(engine.stop).toHaveBeenCalledOnce();
      expect(screen.getByRole("button", { name: "Turn soundtrack on" }))
        .toHaveAttribute("aria-pressed", "false");
    });
  });

  it("disposes the audio engine when the app unmounts", async () => {
    const engine = buildEngine();
    const { unmount } = render(<MusicHarness engine={engine} />);
    fireEvent.click(screen.getByRole("button", { name: "Turn soundtrack on" }));
    await screen.findByRole("button", { name: "Turn soundtrack off" });

    unmount();
    expect(engine.dispose).toHaveBeenCalledOnce();
  });

  it("moves the active arrangement between screen-specific intensity mixes", async () => {
    const engine = buildEngine();
    const { rerender } = render(<MusicHarness engine={engine} />);
    fireEvent.click(screen.getByRole("button", { name: "Turn soundtrack on" }));
    await screen.findByRole("button", { name: "Turn soundtrack off" });

    expect(engine.setScene).toHaveBeenLastCalledWith("welcome");
    rerender(<MusicHarness engine={engine} scene="match" />);

    await waitFor(() => expect(engine.setScene).toHaveBeenLastCalledWith("match"));
  });
});
