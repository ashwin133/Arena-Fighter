import { useState } from "react";
import type { Episode } from "./api";
import { directions, distribution } from "./policy";

const compass = [8, 1, 2, 7, 0, 3, 6, 5, 4];
const arrows = ["Idle", "↑", "↗", "→", "↘", "↓", "↙", "←", "↖"];
const percent = (value: number) => (100 * value).toFixed(1) + "%";

type Step = Episode["steps"][number];

function Policy({ step }: { step: Step }) {
  const [pinned, pin] = useState<number | null>(null);
  const [hover, preview] = useState<number | null>(null);
  if (!step.decision) return <p>Policy and observation unavailable. Record with --diagnostics.</p>;
  const { observation, probs } = step.decision;
  const selected = pinned ?? hover;
  const { movement, fire } = distribution(probs, selected);
  return (
    <>
      <h2>Movement</h2>
      <div className="compass">
        {compass.map((i) => {
          const chosen = step.action % 9 === i;
          return (
            <button
              key={i}
              className={chosen ? "chosen" : ""}
              aria-label={directions[i] + " " + percent(movement[i]) + (chosen ? ", chosen" : "")}
              aria-pressed={pinned === i}
              style={{
                backgroundColor: "rgba(59,210,184," + (0.04 + 0.6 * Math.sqrt(movement[i])) + ")",
              }}
              onPointerEnter={(e) => {
                if (e.pointerType === "mouse") preview(i);
              }}
              onPointerLeave={() => preview(null)}
              onClick={() => {
                preview(null);
                pin(pinned === i ? null : i);
              }}
            >
              <span>{arrows[i]}</span>
              {percent(movement[i])}
            </button>
          );
        })}
      </div>
      <div className="row">
        <small>□ Chosen direction</small>
        {pinned === null ? (
          <small>Click to pin</small>
        ) : (
          <button onClick={() => pin(null)}>Unpin</button>
        )}
      </div>
      <div className="row">
        <strong>Fire command</strong>
        <small>{selected === null ? "All directions" : "Given " + directions[selected]}</small>
      </div>
      {fire === null ? (
        <small>Direction has zero probability.</small>
      ) : (
        <>
          <div className="bar">
            <div style={{ width: percent(fire) }} />
          </div>
          <div className="row">
            <b>Fire {percent(fire)}</b>
            <span>Hold {percent(1 - fire)}</span>
          </div>
        </>
      )}
      <details>
        <summary>Observation · {observation.length} inputs</summary>
        <small>Before the action · normalized values</small>
        <ol start={0}>
          {observation.map((value, i) => (
            <li key={i}>
              {["Agent x", "Agent y", "Gun angle"][i]} {value.toFixed(4)}
            </li>
          ))}
        </ol>
      </details>
    </>
  );
}

interface InspectorProps {
  frame: Episode["frames"][number];
  step?: Step;
  training: boolean;
  future?: number;
  gamma?: number;
  total?: number;
}

export function Inspector({ frame, step, training, future, gamma, total }: InspectorProps) {
  const [match, showMatch] = useState(false);
  const agent = frame.players.find((player) => player.is_you);
  return (
    <aside>
      <div className="tabs">
        <button aria-pressed={!match} onClick={() => showMatch(false)}>
          Policy
        </button>
        <button aria-pressed={match} onClick={() => showMatch(true)}>
          Match
        </button>
      </div>
      {step ? (
        <>
          <h2>
            {directions[step.action % 9]} {step.action >= 9 ? "+ fire" : "+ hold"}
            {step.decision && " · " + percent(step.decision.probs[step.action])}
          </h2>
          <small>
            {training ? "Sampled" : "Greedy"} action {step.action} · tick {frame.tick - 1} →{" "}
            {frame.tick}
          </small>
          <p>
            Reward at this tick <b>{step.reward.toFixed(2)}</b>
          </p>
        </>
      ) : (
        <p>Initial state · step forward for the first decision.</p>
      )}
      {total !== undefined && (
        <p>
          Cumulative <b>{total.toFixed(2)}</b>
        </p>
      )}
      {future !== undefined ? (
        <p>
          Future return · γ {gamma} <b>{future.toFixed(2)}</b>
        </p>
      ) : (
        <small>Future return requires a completed recording.</small>
      )}
      <hr />
      {match ? (
        <>
          <h2>Scoreboard</h2>
          {frame.players.map((player) => (
            <p key={player.id}>
              {player.is_you ? "Agent" : player.id} <b>{player.score}</b>
            </p>
          ))}
        </>
      ) : (
        step && <Policy step={step} />
      )}
      {agent && (
        <>
          <hr />
          <h2>Agent</h2>
          <p>
            Position (x, y){" "}
            <span>
              {Math.round(agent.x)}, {Math.round(agent.y)}
            </span>
          </p>
          <p>
            Gun angle <span>{Math.round((agent.gun_angle * 180) / Math.PI)}°</span>
          </p>
        </>
      )}
    </aside>
  );
}
