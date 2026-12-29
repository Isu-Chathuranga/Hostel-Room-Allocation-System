import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PageHeading from "../../components/PageHeading.jsx";
import AvailabilitySummary from "../../components/AvailabilitySummary.jsx";
import { getOverview } from "../../api/housing.js";
import { formatDate } from "../../api/query.js";

export default function Overview() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    try {
      setData(await getOverview());
    } catch (e) {
      setError(e?.message || "Could not load overview.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  if (loading) return <p className="loading" role="status">Loading overview…</p>;
  if (error) {
    return (
      <div className="banner banner-error" role="alert">
        <div>{error}</div>
        <button className="btn btn-secondary btn-sm" onClick={load}>Retry</button>
      </div>
    );
  }
  if (!data) return null;

  const s = data.summary || {};
  const roomCount = (data.hostels || []).reduce((a, h) => a + (h.room_count || 0), 0);

  return (
    <div>
      <PageHeading
        kicker="Residence Desk"
        title="Overview"
        subtitle="See occupancy, hostel capacity, and recent allocation activity at a glance."
        actions={<Link className="btn btn-primary" to="/rooms">Find a room</Link>}
      />

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Hostels</div>
          <div className="stat-value">{s.hostel_count ?? data.hostels?.length ?? 0}</div>
          <div className="stat-meta">Active residences</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Rooms</div>
          <div className="stat-value">{roomCount}</div>
          <div className="stat-meta">Across all hostels</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Active students</div>
          <div className="stat-value">{s.active_students ?? 0}</div>
          <div className="stat-meta">Registered in system</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Needs room</div>
          <div className="stat-value">{s.needs_room ?? 0}</div>
          <div className="stat-meta"><strong>Action needed</strong></div>
        </div>
      </div>

      <AvailabilitySummary summary={s} title="Campus bed availability" />

      <div className="overview-grid">
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2 className="panel-title">Hostels</h2>
              <p className="panel-sub">Capacity and availability by residence.</p>
            </div>
            <Link className="btn-link" to="/hostels">View all</Link>
          </div>
          <div className="hostel-cards">
            {(data.hostels || []).map((h) => (
              <article className="hostel-card" key={h.id}>
                <div className="hostel-card-top">
                  <div>
                    <h3>{h.name}</h3>
                    <div className="hostel-code">{h.code}</div>
                  </div>
                  <span className="badge badge-neutral">{h.room_count} rooms</span>
                </div>
                <div className="hostel-metrics">
                  <div className="metric"><div className="n">{h.usable_capacity}</div><div className="l">Usable beds</div></div>
                  <div className="metric"><div className="n">{h.free_spaces}</div><div className="l">Free spaces</div></div>
                  <div className="metric"><div className="n">{h.unavailable_rooms}</div><div className="l">Closed rooms</div></div>
                </div>
                <Link className="btn btn-secondary btn-sm" to={`/rooms?hostel_id=${h.id}`}>View rooms</Link>
              </article>
            ))}
            {(data.hostels || []).length === 0 ? (
              <div className="empty"><div className="empty-title">No hostels yet</div><p>Hostel records will appear here.</p></div>
            ) : null}
          </div>
        </section>

        <section className="panel">
          <div className="panel-head">
            <div>
              <h2 className="panel-title">Recent allocations</h2>
              <p className="panel-sub">Latest active stays.</p>
            </div>
            <Link className="btn-link" to="/allocations">View all</Link>
          </div>
          <div className="activity-list">
            {(data.recent_allocations || []).length === 0 ? (
              <div className="empty"><div className="empty-title">No allocations yet</div><p>New assignments will appear here.</p></div>
            ) : (
              (data.recent_allocations || []).map((a) => (
                <div className="activity-item" key={a.id}>
                  <div>
                    <div className="activity-name">{a.student_name}</div>
                    <div className="activity-meta">{a.student_no} · {a.hostel_name} · Room {a.room_number}</div>
                  </div>
                  <div className="activity-time">{formatDate(a.start_date || a.created_at)}</div>
                </div>
              ))
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
