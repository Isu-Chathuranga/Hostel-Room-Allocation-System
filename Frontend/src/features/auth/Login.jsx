import { useState } from "react";

export default function Login({ onLogin, phase }) {
  const [username, setUsername] = useState("warden.demo");
  const [password, setPassword] = useState("demo-password");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }
    setBusy(true);
    try {
      await onLogin({ username: username.trim(), password });
    } catch (err) {
      setError(err?.message || "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-card">
        <div className="login-brand">
          <span className="brand-mark">R</span>
          <span className="brand-name">Residence Desk</span>
        </div>
        <h1 className="login-title">Sign in</h1>
        <p className="login-sub">Use your staff account to manage rooms, students, and allocations.</p>

        {phase === "unavailable" ? (
          <div className="banner banner-error" role="alert" style={{ marginBottom: 16 }}>The service is unavailable right now. Try again.</div>
        ) : null}
        {error ? <div className="banner banner-error" role="alert" style={{ marginBottom: 16 }}>{error}</div> : null}

        <form onSubmit={submit} noValidate>
          <div className="field">
            <label className="label" htmlFor="username">Username</label>
            <input id="username" className="input" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" />
          </div>
          <div className="field">
            <label className="label" htmlFor="password">Password</label>
            <input id="password" className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
          </div>
          <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>

        <p className="login-note">Demo mode: any username works. Use a username containing “admin” to see administrator controls.</p>
      </div>
    </div>
  );
}
