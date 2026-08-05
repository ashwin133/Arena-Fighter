import { useCallback, useEffect, useRef, useState } from "react";

import { ArenaMusic, type MusicEngine, type MusicScene } from "./ArenaMusic";

export type MusicStatus = "off" | "starting" | "on" | "unavailable";

interface ArenaMusicOptions {
  createEngine?: () => MusicEngine;
  isSupported?: () => boolean;
  scene?: MusicScene;
}

const createDefaultEngine = (): MusicEngine => new ArenaMusic();
const supportsWebAudio = (): boolean =>
  typeof window !== "undefined" && typeof window.AudioContext === "function";

export function useArenaMusic(options: ArenaMusicOptions = {}) {
  const createEngine = options.createEngine ?? createDefaultEngine;
  const isSupported = options.isSupported ?? supportsWebAudio;
  const scene = options.scene ?? "welcome";
  const engineRef = useRef<MusicEngine | null>(null);
  const mountedRef = useRef(false);
  const [status, setStatus] = useState<MusicStatus>("off");

  useEffect(() => {
    mountedRef.current = true;
    const handleVisibility = () => {
      const engine = engineRef.current;
      if (!engine) return;
      const operation = document.hidden ? engine.suspend() : engine.resume();
      void operation.catch(() => undefined);
    };
    document.addEventListener("visibilitychange", handleVisibility);
    return () => {
      mountedRef.current = false;
      document.removeEventListener("visibilitychange", handleVisibility);
      engineRef.current?.dispose();
      engineRef.current = null;
    };
  }, []);

  useEffect(() => {
    engineRef.current?.setScene(scene);
  }, [scene]);

  const toggle = useCallback(async () => {
    if (status === "starting" || status === "unavailable") return;

    if (status === "on") {
      const engine = engineRef.current;
      engineRef.current = null;
      setStatus("off");
      if (engine) await engine.stop().catch(() => undefined);
      return;
    }

    if (!isSupported()) {
      setStatus("unavailable");
      return;
    }

    const engine = createEngine();
    engineRef.current = engine;
    engine.setScene(scene);
    setStatus("starting");
    try {
      await engine.start();
      if (mountedRef.current && engineRef.current === engine) setStatus("on");
    } catch {
      engine.dispose();
      if (engineRef.current === engine) engineRef.current = null;
      if (mountedRef.current) setStatus("unavailable");
    }
  }, [createEngine, isSupported, scene, status]);

  return { status, toggle } as const;
}
