import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import AppShell from "./components/AppShell.jsx";
import Login from "./features/auth/Login.jsx";
import Overview from "./features/overview/Overview.jsx";
import Hostels from "./features/hostels/Hostels.jsx";
import Rooms from "./features/rooms/Rooms.jsx";
import Students from "./features/students/Students.jsx";
import Allocations from "./features/allocations/Allocations.jsx";
import { getSession, login as apiLogin, logout as apiLogout } from "./api/housing.js";
import { setCsrfToken, request } from "./api/client.js";
import { can } from "./features/auth/session.js";

export default function App() {
  const [account, setAccount] = useState(null);
  const [phase, setPhase] = useState("loading");
  const [error, setError] = useState("");
  const location = useLocation();
  const navigate = useNavigate();

  async function bootstrap() {
    setPhase("loading");
    setError("");
    try {
      const me = await getSession();
      setAccount(me);
      setPhase(me ? "ready" : "anonymous");
    } catch (e) {
      if (e?.status === 401) {
        setAccount(null);
        setPhase("anonymous");
        return;
      }
      setAccount(null);
      setPhase("unavailable");
      setError(e?.message || "Could not connect to the server.");
    }
  }

  useEffect(() => { bootstrap(); }, []);

  async function handleLogin(credentials) {
    try { await request("/auth/csrf/"); } catch { /* demo fallback */ }
    const me = await apiLogin(credentials);
    setAccount(me);
    setPhase("ready");
    const to = location.state?.from || "/";
    navigate(to, { replace: true });
    return me;
  }

  async function handleLogout() {
    try { await apiLogout(); } catch { /* local logout */ }
    setCsrfToken("");
    setAccount(null);
    setPhase("anonymous");
    navigate("/login", { replace: true });
  }

  function guard(children, permission) {
    if (phase === "loading") return <div className="main"><p className="loading" role="status">Loading account…</p></div>;
    if (phase === "unavailable") {
      return (
        <div className="main">
          <div className="banner banner-error" role="alert">
            <div>
              <strong>Could not load your session.</strong>
              <div style={{ marginTop: 4 }}>{error}</div>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={bootstrap}>Retry</button>
          </div>
        </div>
      );
    }
    if (phase === "anonymous") return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
    if (permission && !can(account, permission)) {
      return (
        <div className="main">
          <div className="panel panel-pad">
            <h2 className="panel-title">Access not available</h2>
            <p className="muted" style={{ marginTop: 8 }}>Your account does not have permission to view this page.</p>
          </div>
        </div>
      );
    }
    return children;
  }

  return (
    <Routes>
      <Route path="/login" element={phase === "ready" ? <Navigate to="/" replace /> : <Login onLogin={handleLogin} phase={phase} />} />
      <Route element={<AppShell account={account} onLogout={handleLogout} />}>
        <Route path="/" element={guard(<Overview account={account} />)} />
        <Route path="/hostels" element={guard(<Hostels account={account} />)} />
        <Route path="/rooms" element={guard(<Rooms account={account} />)} />
        <Route path="/rooms/:roomId" element={guard(<Rooms account={account} />)} />
        <Route path="/rooms/:roomId/assign" element={guard(<Rooms account={account} assignMode />, "allocations.write")} />
        <Route path="/students" element={guard(<Students account={account} />)} />
        <Route path="/allocations" element={guard(<Allocations account={account} />)} />
        <Route path="/allocations/:allocationId" element={guard(<Allocations account={account} />)} />
        <Route path="*" element={guard(<div className="panel panel-pad"><h2 className="panel-title">Page not found</h2><p className="muted" style={{ marginTop: 8 }}>The page you requested does not exist.</p></div>)} />
      </Route>
    </Routes>
  );
}
