import { useEffect, useState, type ReactNode } from "react";
import type { z } from "zod";
import { episodeSchema, indexSchema, label, read, runs, type RunIndex } from "./api";
import { usePoll } from "./usePoll";
import { Live } from "./Live";
import { metrics } from "./analytics";
import { Dashboard } from "./Dashboard";
import { Playback } from "./Playback";

export function Resource<T>({ path, schema, children }: {
  path: string; schema: z.ZodType<T>; children: (value: T) => ReactNode;
}) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    read(path, schema, controller.signal).then(value => {
      if (!controller.signal.aborted) setData(value);
    }).catch(reason => {
      if (!controller.signal.aborted) setError(reason.message);
    });
    return () => controller.abort();
  }, [path, schema, attempt]);

  if (error) return <div role="alert">{error} <button onClick={() => {
    setError(""); retry(attempt + 1);
  }}>Retry</button></div>;
  if (data === undefined) return <p role="status">Loading…</p>;
  return children(data);
}

export function Viewer() {
  const [selection, select] = useState("");
  const [refresh, reload] = useState(0);
  return <Resource key={refresh} path="/viewer/runs" schema={runs}>{items => {
    const id = items.find(item => item.run_id === selection)?.run_id ?? items[0]?.run_id;
    const path = "/viewer/runs/" + id;
    return <>
      <header><strong>Arena Fighter</strong> Training replay
        <select aria-label="Run" value={id} onChange={event => select(event.target.value)}>
          {items.map(run => <option key={run.run_id} value={run.run_id}>
            {new Date(run.created_at).toLocaleString()} · {run.run_id.slice(0, 8)}
          </option>)}
        </select>
        <button onClick={() => reload(refresh + 1)}>Refresh</button>
      </header>
      {id ? <Resource key={id} path={path} schema={indexSchema}>
        {index => <Run index={index} path={path} />}
      </Resource> : <p>No runs yet. Train with <code>--record-every 1</code> and refresh.</p>}
    </>;
  }}</Resource>;
}

const complete = (run: RunIndex) => run.complete;

function Run({ index: initial, path }: { index: RunIndex; path: string }) {
  const [mode, setMode] = useState("replay");
  const update = usePoll(path, indexSchema, 1500, !initial.complete, complete);
  const index = update.value ?? initial;
  const [selected, select] = useState("");
  const [filter, setFilter] = useState("all");
  const { arena, algorithm } = index.manifest;
  const games = index.episodes.filter(game => filter === "all" || game.context.mode === filter);
  const active = mode === "follow" ? games.at(-1) : games.find(game => game.key === selected) ?? games[0];
  return <main>
    <nav>
      <h2>REINFORCE · {index.manifest.run_id.slice(0, 8)}</h2>
      <small>{algorithm.num_episodes} episodes · {arena.max_opponents} bots · {arena.simulation.tick_hz} Hz</small>
      <select className="mode" aria-label="Viewer mode" value={mode} onChange={event => setMode(event.target.value)}>
        <option value="replay">Replay</option>
        <option value="metrics">Run metrics</option>
        <option value="follow">Follow latest recording</option>
        {index.manifest.live && <option value="live">Live preview</option>}
      </select>
      {update.failed && <p role="alert">Run updates interrupted. Retrying…</p>}
      <div className="tabs">{["all","training","evaluation"].map(mode =>
        <button key={mode} aria-pressed={filter === mode} onClick={() => setFilter(mode)}>{mode}</button>)}</div>
      <div className="games">{games.map(game =>
        <button key={game.key} aria-current={game === active} onClick={() => { select(game.key); setMode("replay"); }}>
          {label(game.context)}
        </button>)}</div>
    </nav>
    {mode === "metrics" ? (index.complete ? <Resource path={path + "/metrics"} schema={metrics}>
      {data => <Dashboard data={data} />}
    </Resource> : <p>Loss, entropy and evaluation summaries arrive at the end of training.</p>)
    : mode === "live" ? (index.complete ? <p>Training finished. Select a recording to replay it.</p>
      : <Live path={path} config={arena.simulation} />) : active ? <Resource key={active.key} path={path + "/episodes/" + active.key} schema={episodeSchema}>
      {game => <Playback gamma={algorithm.gamma} game={game} config={arena.simulation} />}
    </Resource> : <p>No completed recordings for this filter.</p>}
  </main>;
}
