import { useState } from "react";
import { line, type Metrics } from "./analytics";

function Trend({ title, values }: { title: string; values: (number | null)[] }) {
  const { low, high, path } = line(values);
  return (
    <section>
      <h2>{title}</h2>
      {!path.trim() ? (
        <small>Unavailable</small>
      ) : (
        <>
          <div className="row">
            <small>Min {low.toFixed(3)}</small>
            <small>Max {high.toFixed(3)}</small>
          </div>
          <svg
            className="trend"
            viewBox="0 0 100 40"
            preserveAspectRatio="none"
            role="img"
            aria-label={title}
          >
            <path d={values.length === 1 ? "M0 20H100" : path} />
          </svg>
          <div className="row">
            <small>First {values[0]?.toFixed(3)}</small>
            <small>Last {values.at(-1)?.toFixed(3)}</small>
          </div>
        </>
      )}
    </section>
  );
}

export function Dashboard({ data }: { data: Metrics }) {
  const training = data.filter((row) => "total_reward" in row);
  const evaluations = data.filter((row) => "mean_reward" in row);
  const [first, setFirst] = useState(0);
  const [second, setSecond] = useState(training.length - 1);
  if (!training.length) return <p>Training metrics are available when the run finishes.</p>;
  const fields = ["total_reward", "steps", "loss", "entropy"] as const;
  return (
    <section className="dashboard">
      <h1>Training · {training.length} episodes</h1>
      <div className="trends">
        <Trend title="Total reward" values={training.map((row) => row.total_reward)} />
        <Trend title="Policy loss" values={training.map((row) => row.loss)} />
        <Trend title="Mean entropy" values={training.map((row) => row.entropy)} />
        <Trend
          title="Evaluation mean by batch"
          values={evaluations.map((row) => row.mean_reward)}
        />
      </div>
      <h2>Compare training episodes</h2>
      <table>
        <thead>
          <tr>
            <th>Metric</th>
            {[first, second].map((choice, column) => (
              <th key={column}>
                <select
                  aria-label={"Episode " + (column ? "B" : "A")}
                  value={choice}
                  onChange={(event) => (column ? setSecond : setFirst)(Number(event.target.value))}
                >
                  {training.map((row, i) => (
                    <option key={row.episode} value={i}>
                      Ep {row.episode + 1}
                    </option>
                  ))}
                </select>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {fields.map((field) => (
            <tr key={field}>
              <td>{field.replace("_", " ")}</td>
              {[first, second].map((choice, i) => (
                <td key={i}>{training[choice][field]?.toLocaleString() ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <h2>Evaluation batches</h2>
      {evaluations.length ? (
        <table>
          <thead>
            <tr>
              <th>After episode</th>
              <th>Games</th>
              <th>Mean</th>
              <th>Std dev</th>
            </tr>
          </thead>
          <tbody>
            {evaluations.map((row) => (
              <tr key={row.episode + "-" + row.is_final}>
                <td>
                  {row.is_final ? "Final" : "Periodic"} · {row.episode + 1}
                </td>
                <td>{row.n_episodes}</td>
                <td>{row.mean_reward.toFixed(2)}</td>
                <td>{row.std_reward.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <small>No evaluations in this run.</small>
      )}
    </section>
  );
}
