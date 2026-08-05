import type { MusicStatus } from "../audio/useArenaMusic";

interface MusicControlProps {
  status: MusicStatus;
  onToggle: () => void | Promise<void>;
}

const STATUS_LABELS: Record<MusicStatus, string> = {
  off: "Off",
  starting: "Starting",
  on: "On",
  unavailable: "Unavailable",
};

export function MusicControl({ status, onToggle }: MusicControlProps) {
  const active = status === "on";
  const disabled = status === "starting" || status === "unavailable";
  const actionLabel = active ? "Turn soundtrack off" : "Turn soundtrack on";

  return (
    <button
      type="button"
      className={`music-control music-control--${status}`}
      aria-label={status === "unavailable" ? "Soundtrack unavailable" : actionLabel}
      aria-pressed={active}
      disabled={disabled}
      title={status === "unavailable" ? "Web Audio is unavailable in this browser" : actionLabel}
      onClick={() => void onToggle()}
    >
      <span className="music-control__visual" aria-hidden="true">
        <i /><i /><i /><i />
      </span>
      <span className="music-control__copy">
        <span>Soundtrack</span>
        <strong>{STATUS_LABELS[status]}</strong>
      </span>
    </button>
  );
}
