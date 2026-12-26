import type { GameStore } from "../game/GameStore";

function playImpact(context: AudioContext): void {
  const start = context.currentTime;
  const buzz = context.createOscillator();
  const volume = context.createGain();
  buzz.type = "sawtooth";
  buzz.frequency.setValueAtTime(320, start);
  buzz.frequency.exponentialRampToValueAtTime(64, start + 0.08);
  volume.gain.setValueAtTime(0, start);
  volume.gain.linearRampToValueAtTime(0.12, start + 0.004);
  volume.gain.exponentialRampToValueAtTime(0.0001, start + 0.15);
  buzz.connect(volume).connect(context.destination);
  buzz.start(start);
  buzz.stop(start + 0.15);
}

function playDing(context: AudioContext, start: number): void {
  const bell = context.createOscillator();
  const volume = context.createGain();
  bell.type = "sine";
  bell.frequency.setValueAtTime(1318.5, start);
  volume.gain.setValueAtTime(0, start);
  volume.gain.linearRampToValueAtTime(0.11, start + 0.003);
  volume.gain.exponentialRampToValueAtTime(0.0001, start + 0.36);
  bell.connect(volume).connect(context.destination);
  bell.start(start);
  bell.stop(start + 0.36);
}

export function attachHitFeedback(store: GameStore, sound: boolean): () => void {
  let context: AudioContext | undefined;
  let lastImpact = -Infinity;
  const unlock = () => {
    if (!sound || !window.AudioContext) return;
    context ??= new AudioContext();
    if (context.state === "suspended") void context.resume();
  };
  window.addEventListener("keydown", unlock);
  window.addEventListener("pointerdown", unlock);
  if (navigator.userActivation?.hasBeenActive) unlock();

  let previous = store.getState().snapshot;
  const unsubscribe = store.subscribe(() => {
    const { snapshot, welcome } = store.getState();
    const prior = previous;
    previous = snapshot;
    if (!snapshot || !prior || prior.round !== snapshot.round || document.hidden) return;
    const id = welcome?.your_id ?? snapshot.you?.id;
    const before = prior.players.find((player) => player.id === id);
    const after = snapshot.players.find((player) => player.id === id);
    if (!before || !after) return;
    const received = (after.hit_count ?? 0) - (before.hit_count ?? 0);
    const now = performance.now();
    const impact = received > 0 && now - lastImpact >= 120;
    if (impact) {
      lastImpact = now;
      navigator.vibrate?.(100);
    }
    if (context?.state !== "running") return;
    if (impact) playImpact(context);

    // Older servers only supply net score and the incoming hit counter.
    const landed = after.scoring_hits !== undefined && before.scoring_hits !== undefined
      ? after.scoring_hits - before.scoring_hits
      : after.score - before.score + received;
    // Keep simultaneous awards audible without queuing a long burst after a stall.
    for (let index = 0; index < Math.min(landed, 3); index++) {
      playDing(context, context.currentTime + index * 0.06);
    }
  });

  return () => {
    unsubscribe();
    window.removeEventListener("keydown", unlock);
    window.removeEventListener("pointerdown", unlock);
    void context?.close();
  };
}
