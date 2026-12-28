import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PageHeading from "../../components/PageHeading.jsx";
import { getHostels } from "../../api/housing.js";
import { can } from "../auth/session.js";

export default function Hostels({ account }) {
  const [q, setQ] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try { setData(await getHostels({ q })); }
    catch (e) { setError(e?.message || "Could not load hostels."); }
    finally { setLoading(false); }
  }

  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [q]);

  return (
    <div>
      <PageHeading
        kicker="Inventory"
        title="Hostels"
        subtitle="Browse residences and open a hostel to manage its rooms."
        actions={can(account, "inventory.write") ? <button className="btn btn-primary" onClick={() => alert("Hostel create form is available after backend inventory endpoints are connected.")}>Add hostel</button> : null}
      />

      <div className="toolbar">
        <div className="field grow">
          <label className="label" htmlFor="hostel-q">Search hostels</label>
          <div className="search-wrap">
            <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
            <input id="hostel-q" className="input" placeholder="Search by name or code" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
        </div>
      </div>

      {error ? <div className="banner banner-error" role="alert"><div>{error}</div><button className="btn btn-secondary btn-sm" onClick={load}>Retry</button></div> : null}
      {loading ? <p className="loading" role="status">Loading hostels…</p> : null}

      {!loading && data ? (
        <div className="panel">
          <div className="panel-head">
            <div>
              <h2 className="panel-title">All hostels</h2>
              <p className="panel-sub">{data.count ?? data.results?.length ?? 0} hostel(s)</p>
            </div>
          </div>
          <div className="hostel-cards">
            {(data.results || []).map((h) => (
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
            {(data.results || []).length === 0 ? (
              <div className="empty" style={{gridColumn:"1/-1"}}>
                <div className="empty-title">No hostels found</div>
                <p>Try a different name or code.</p>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}
