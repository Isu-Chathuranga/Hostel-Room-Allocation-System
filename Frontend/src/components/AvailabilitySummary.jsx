import { percent } from "../api/query.js";

export default function AvailabilitySummary({ summary, title = "Bed availability" }) {
  if (!summary) return null;
  const occupied = Number(summary.occupied || 0);
  const available = Number(summary.available || 0);
  const closed = Number(summary.closed_beds || 0);
  const usable = Number(summary.usable_beds ?? occupied + available);
  const total = Number(summary.total_beds ?? occupied + available + closed);
  const pct = summary.occupancy_percent ?? percent(occupied, usable);
  const occW = total ? (occupied / total) * 100 : 0;
  const availW = total ? (available / total) * 100 : 0;
  const closedW = total ? (closed / total) * 100 : 0;

  return (
    <div className="summary-strip" aria-label="Occupancy summary">
      <div className="summary-main">
        <div className="summary-kicker">{title}</div>
        <div className="summary-big">
          {pct === null ? "No usable beds" : `${pct}%`}
          {pct !== null ? <span>occupied</span> : null}
        </div>
        <div style={{ marginTop: 8, fontSize: 13, color: "#C9CFE3" }}>
          {usable > 0 ? `${occupied} of ${usable} usable beds filled` : `${occupied} occupied · ${total} total spaces`}
        </div>
      </div>
      <div className="summary-bar">
        <div className="bar-track" role="img" aria-label={`Occupied ${occupied}, available ${available}, closed ${closed} out of ${total} total spaces`}>
          <div className="bar-seg occupied" style={{ width: `${occW}%` }} />
          <div className="bar-seg available" style={{ width: `${availW}%` }} />
          <div className="bar-seg closed" style={{ width: `${closedW}%` }} />
        </div>
        <div className="bar-legend">
          <span><span className="legend-dot occupied" />Occupied</span>
          <span><span className="legend-dot available" />Available</span>
          <span><span className="legend-dot closed" />Closed</span>
        </div>
      </div>
      <div className="summary-stats">
        <div className="summary-stat"><div className="n">{occupied}</div><div className="l">Occupied</div></div>
        <div className="summary-stat"><div className="n">{available}</div><div className="l">Available</div></div>
        <div className="summary-stat"><div className="n">{closed}</div><div className="l">Closed</div></div>
      </div>
    </div>
  );
}
