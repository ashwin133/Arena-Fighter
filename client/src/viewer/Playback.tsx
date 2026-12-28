import { useEffect, useState } from "react";
import { line, rewards } from "./analytics";
import { ArenaCanvas } from "../components/ArenaCanvas";
import { asSnapshot, label, type Episode, type Simulation } from "./api";
import { Replay } from "./Replay";

const directions = ["Idle","North","Northeast","East","Southeast","South","Southwest","West","Northwest"];

export function Playback({ game, config, gamma }: { gamma: number; game: Episode; config: Simulation }) {
  const [source] = useState(() => new Replay(
    game.frames.map(frame => asSnapshot(frame, config)), config.tick_hz, config.arena.width,
  ));
  const [timeline] = useState(() => {
    const result = rewards(game.steps.map(step => step.reward), gamma);
    return { ...result, ...line(result.total) };
  });
  const [tick, setTick] = useState(0);
  const [playing, setPlaying] = useState(false);

  function seek(target: number) {
    source.seek(target);
    setPlaying(false);
    setTick(source.tick);
  }

  function toggle() {
    if (source.playing) source.pause(performance.now());
    else source.play(performance.now());
    setTick(source.tick);
    setPlaying(source.playing);
  }

  useEffect(() => {
    if (!playing) return;
    let frame: number;
    function sync() {
      setTick(source.tick);
      if (source.playing) frame = requestAnimationFrame(sync);
      else setPlaying(false);
    }
    frame = requestAnimationFrame(sync);
    return () => cancelAnimationFrame(frame);
  }, [source, playing]);

  useEffect(() => {
    function keyboard(event: KeyboardEvent) {
      if (event.target instanceof HTMLElement && event.target.closest("select, input, button")) return;
      if (event.altKey || event.metaKey || event.ctrlKey) return;
      const delta = event.shiftKey ? config.tick_hz : 1;
      switch (event.code) {
        case "Space": toggle(); break;
        case "ArrowLeft": seek(source.tick - delta); break;
        case "ArrowRight": seek(source.tick + delta); break;
        case "Home": seek(0); break;
        case "End": seek(source.end); break;
        default: return;
      }
      event.preventDefault();
    }
    window.addEventListener("keydown", keyboard);
    return () => window.removeEventListener("keydown", keyboard);
  });

  const previous = timeline.events.filter(event => event < tick).at(-1);
  const next = timeline.events.find(event => event > tick);
  const frame = game.frames[tick];
  const step = game.steps[tick - 1];
  return <>
    <section className="viewer">
      <h1>{label(game.context)} <small>{game.context.mode}</small></h1>
      <div className="stage"><ArenaCanvas source={source} label="Recorded arena" /></div>
      <div className="row">
        <span>Cumulative reward <b>{timeline.total[tick].toFixed(2)}</b></span>
        <div><button disabled={previous === undefined} onClick={() => seek(previous ?? 0)}>‹ Previous event</button>
          <button disabled={next === undefined} onClick={() => seek(next ?? source.end)}>Next event ›</button></div>
      </div>
      <div className="timeline">
        <svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-label="Cumulative reward" role="img">
          <path d={timeline.path} />
          <line x1={100 * tick / source.end} x2={100 * tick / source.end} y1="0" y2="40" />
        </svg>
      <input aria-label="Seek to tick" type="range" min={0} max={source.end} value={tick}
        aria-valuetext={frame.elapsed_seconds.toFixed(2) + " seconds, tick " + tick}
        onChange={event => seek(event.target.valueAsNumber)} />
      </div>
      <div className="transport">
        <span>{frame.elapsed_seconds.toFixed(2)}s <small>Tick {tick}</small></span>
        <div>
          <button aria-label="Start" onClick={() => seek(0)}>Ⅰ‹</button>
          <button aria-label="Previous tick" onClick={() => seek(tick - 1)}>‹</button>
          <button className="play" aria-label={playing ? "Pause" : "Play"} onClick={toggle}>{playing ? "Ⅱ" : "▶"}</button>
          <button aria-label="Next tick" onClick={() => seek(tick + 1)}>›</button>
          <button aria-label="End" onClick={() => seek(source.end)}>›Ⅰ</button>
        </div>
        <select aria-label="Playback speed" defaultValue={1} onChange={event => source.setSpeed(Number(event.target.value), performance.now())}>
          {[0.1,0.25,0.5,1,2,4,8].map(speed => <option key={speed} value={speed}>{speed}×</option>)}
        </select>
      </div>
    </section>
    <aside>
      {step ? <>
        <h2>{directions[step.action % 9]} {step.action >= 9 && "+ fire"}</h2>
        <small>Action {step.action} · tick {tick - 1} → {tick}</small>
        <p>Reward at this tick <b>{step.reward.toFixed(2)}</b></p>
      </> : <p>Initial state</p>}
      <p>Future return · γ {gamma} <b>{timeline.future[tick].toFixed(2)}</b></p>
      <h2>Scoreboard</h2>
      {frame.players.map(player => <p key={player.id}>{player.is_you ? "Agent" : player.id} <b>{player.score}</b></p>)}
    </aside>
  </>;
}
