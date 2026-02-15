/**
 * Format elapsed seconds into mm:ss.
 * @param {number} elapsedSeconds
 * @returns {string}
 */
export const formatElapsedTime = (elapsedSeconds) => {
  const totalSeconds = Math.max(0, Math.floor(elapsedSeconds));
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
};

/**
 * Resolve elapsed round seconds from a snapshot, falling back to tick/tickHz.
 * @param {{ round_elapsed_seconds?: number, tick?: number }} snapshot
 * @param {number} tickHz
 * @returns {number}
 */
export const resolveSnapshotElapsedSeconds = (snapshot, tickHz) => {
  if (Number.isFinite(snapshot?.round_elapsed_seconds)) {
    return snapshot.round_elapsed_seconds;
  }
  const tick = Number.isFinite(snapshot?.tick) ? snapshot.tick : 0;
  return tick / Math.max(1, tickHz);
};
