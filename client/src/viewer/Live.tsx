import { Inspector } from "./Inspector";
import { useMemo } from "react";
import { usePoll } from "./usePoll";
import { z } from "zod";
import { ArenaCanvas } from "../components/ArenaCanvas";
import type { FrameSource } from "../game/FrameSource";
import { asSnapshot, context, label, step, visualFrame, type Simulation } from "./api";

const packet = z.object({ context, frame: visualFrame, step, total_reward: z.number() }).nullable();

export function Live({ path, config }: { path: string; config: Simulation }) {
  const { value, failed } = usePoll(path + "/live", packet, 70, true);
  const source = useMemo<FrameSource | null>(() => {
    if (!value) return null;
    const current = asSnapshot(value.frame, config);
    const hits = new Map<string, number>();
    return {
      getFrame: () => ({
        snapshot: {
          current,
          selfLabel: "AGENT",
          previous: null,
          alpha: 1,
          hits,
          welcome: null,
          arenaSize: config.arena.width,
        },
        timeMs: current.elapsed_seconds * 1000,
      }),
    };
  }, [value, config]);
  if (failed) return <p role="alert">Live connection lost. Retrying…</p>;
  if (!value || !source) return <p role="status">Waiting for a live frame…</p>;
  const current = value.frame;
  return (
    <>
      <section className="viewer">
        <h1>
          {label(value.context)} <small>Live preview · sampled frames</small>
        </h1>
        <div className="stage">
          <ArenaCanvas source={source} label="Live training arena" />
        </div>
        Tick {current.tick} · {current.elapsed_seconds.toFixed(2)}s
      </section>
      <Inspector
        frame={current}
        step={value.step}
        training={value.context.mode === "training"}
        total={value.total_reward}
      />
    </>
  );
}
