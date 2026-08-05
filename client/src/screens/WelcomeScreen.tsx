import { type FormEvent, type ReactNode, useState } from "react";

import { BrandMark } from "../components/BrandMark";

interface WelcomeScreenProps {
  busy: boolean;
  error: string | null;
  musicControl?: ReactNode;
  onAuthenticate: (mode: "login" | "register", email: string, password: string) => Promise<void>;
}

export function WelcomeScreen({ busy, error, musicControl, onAuthenticate }: WelcomeScreenProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void onAuthenticate("login", email.trim(), password);
  };

  return (
    <main className="welcome-shell">
      <div className="ambient-field" aria-hidden="true">
        <div className="ambient-orbit ambient-orbit--one" />
        <div className="ambient-orbit ambient-orbit--two" />
        <div className="ambient-glow" />
      </div>

      <header className="welcome-nav">
        <BrandMark />
        <div className="welcome-nav__actions">
          <div className="system-status"><span /> Arena network available</div>
          {musicControl}
        </div>
      </header>

      <section className="welcome-content">
        <div className="welcome-story">
          <p className="eyebrow">Movement. Timing. Precision.</p>
          <h1>Own the space.<br /><em>Control the round.</em></h1>
          <p className="welcome-copy">
            Enter a live arena where every line of fire matters. Read the room,
            break the pattern, and climb the board.
          </p>
          <div className="feature-strip" aria-label="Game features">
            <div><span>01</span><strong>Live</strong><small>Authoritative combat</small></div>
            <div><span>02</span><strong>Fast</strong><small>60 Hz simulation</small></div>
            <div><span>03</span><strong>Ranked</strong><small>Round score history</small></div>
          </div>
        </div>

        <div className="access-panel">
          <div className="access-panel__header">
            <p className="eyebrow">Pilot access</p>
            <h2>Enter the arena</h2>
            <p>Use an existing pilot identity or create one instantly.</p>
          </div>

          <form id="authForm" onSubmit={submit} className="auth-form">
            <label className="control-field">
              <span>Email address</span>
              <input
                id="email"
                type="email"
                autoComplete="username"
                placeholder="pilot@arena.io"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
                disabled={busy}
              />
            </label>
            <label className="control-field">
              <span>Access phrase</span>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                placeholder="Minimum 8 characters"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                minLength={8}
                required
                disabled={busy}
              />
            </label>

            <p
              id="authInfo"
              className={`form-message${error ? " form-message--error" : ""}`}
              role="status"
              aria-live="polite"
            >
              {error ?? "Your access token stays in memory for this session."}
            </p>

            <button id="loginBtn" className="button button--primary button--wide" disabled={busy}>
              <span>{busy ? "Authorising…" : "Continue"}</span>
              <span aria-hidden="true">↗</span>
            </button>
            <button
              id="registerBtn"
              type="button"
              className="button button--quiet button--wide"
              disabled={busy || email.trim() === "" || password.length < 8}
              onClick={() => void onAuthenticate("register", email.trim(), password)}
            >
              Create pilot identity
            </button>
          </form>

          <footer className="access-panel__footer">
            <span className="pulse-dot" /> Secured game-token handshake
          </footer>
        </div>
      </section>

      <footer className="welcome-footer">
        <span>ARENA / LDN-01</span>
        <span>Build 0.1 · Browser client</span>
      </footer>
    </main>
  );
}
