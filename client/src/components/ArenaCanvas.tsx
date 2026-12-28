import { useEffect, useRef } from "react";

import type { FrameSource } from "../game/FrameSource";
import { renderArena, resizeCanvas } from "../game/renderer";

interface ArenaCanvasProps {
  source: FrameSource;
  label: string;
}

export function ArenaCanvas({ source, label }: ArenaCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let animationFrame = 0;
    const resizeObserver = new ResizeObserver(() => resizeCanvas(canvas));
    resizeObserver.observe(canvas);
    resizeCanvas(canvas);

    const render = (now: number) => {
      const frame = source.getFrame(now);
      renderArena(canvas, frame.snapshot, frame.timeMs, motion.matches);
      animationFrame = window.requestAnimationFrame(render);
    };
    animationFrame = window.requestAnimationFrame(render);

    return () => {
      resizeObserver.disconnect();
      window.cancelAnimationFrame(animationFrame);
    };
  }, [source]);

  return (
    <canvas
      ref={canvasRef}
      className="arena-canvas"
      role="img"
      aria-label={label}
    />
  );
}
