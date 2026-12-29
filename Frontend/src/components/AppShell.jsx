import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { initials } from "../api/query.js";
import { roleLabel } from "../features/auth/session.js";

const nav = [
  { to: "/", label: "Overview", end: true },
  { to: "/hostels", label: "Hostels" },
  { to: "/rooms", label: "Rooms" },
  { to: "/students", label: "Students" },
  { to: "/allocations", label: "Allocations" },
];

export default function AppShell({ account, onLogout }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="app">
      <header className={`topbar ${open ? "open" : ""}`}>
        <div className="topbar-inner">
          <NavLink to="/" className="brand" onClick={() => setOpen(false)}>
            <span className="brand-mark">R</span>
            <span className="brand-name">Residence Desk</span>
          </NavLink>

          <button className="mobile-toggle" aria-label={open ? "Close menu" : "Open menu"} aria-expanded={open} onClick={() => setOpen(v => !v)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              {open ? <path d="M6 6l12 12M18 6 6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>

          <nav className="nav" aria-label="Primary">
            {nav.map(item => (
              <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => isActive ? "active" : ""} onClick={() => setOpen(false)}>
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="userbox desktop">
            <div className="avatar" aria-hidden="true">{initials(account?.full_name || account?.username)}</div>
            <div className="user-meta">
              <div className="user-name">{account?.full_name || account?.username || "User"}</div>
              <div className="user-role">{roleLabel(account)}</div>
            </div>
            <button className="btn-ghost" onClick={onLogout}>Sign out</button>
          </div>

          <div className="userbox mobile">
            <div style={{display:"flex", alignItems:"center", gap:12}}>
              <div className="avatar" aria-hidden="true">{initials(account?.full_name || account?.username)}</div>
              <div className="user-meta">
                <div className="user-name">{account?.full_name || account?.username || "User"}</div>
                <div className="user-role">{roleLabel(account)}</div>
              </div>
            </div>
            <button className="btn-ghost" onClick={onLogout}>Sign out</button>
          </div>
        </div>
      </header>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
