import { useEffect, useRef } from "react";

import type { GameStore } from "../game/GameStore";
import { renderArena, resizeCanvas } from "../game/renderer";

interface ArenaCanvasProps {
  store: GameStore;
}

export function ArenaCanvas({ store }: ArenaCanvasProps) {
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
      renderArena(canvas, store.getRenderSnapshot(now), now, motion.matches);
      animationFrame = window.requestAnimationFrame(render);
    };
    animationFrame = window.requestAnimationFrame(render);

    return () => {
      resizeObserver.disconnect();
      window.cancelAnimationFrame(animationFrame);
    };
  }, [store]);

  return (
    <canvas
      ref={canvasRef}
      className="arena-canvas"
      role="img"
      aria-label="Live Arena Fighter match"
    />
  );
}
