import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import PageHeading from "../../components/PageHeading.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";
import { getAllocations, getAllocation, checkout, transfer, getRooms, getHostels } from "../../api/housing.js";
import { can } from "../auth/session.js";
import { formatDate } from "../../api/query.js";

export default function Allocations({ account }) {
  const navigate = useNavigate();
  const { allocationId } = useParams();
  const [status, setStatus] = useState("active");
  const [q, setQ] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [transferMode, setTransferMode] = useState(false);
  const [destRooms, setDestRooms] = useState([]);
  const [destId, setDestId] = useState("");
  const [destLoading, setDestLoading] = useState(false);

  async function load() {
    setLoading(true);
    setError("");
    try { setData(await getAllocations({ status, q, page: 1, page_size: 20 })); }
    catch (e) { setError(e?.message || "Could not load allocations."); }
    finally { setLoading(false); }
  }

  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [status, q]);

  useEffect(() => {
    let ignore = false;
    async function loadOne() {
      if (!allocationId) { setSelected(null); return; }
      try { const a = await getAllocation(allocationId); if (!ignore) setSelected(a); } catch { if (!ignore) setSelected(null); }
    }
    loadOne();
    return () => { ignore = true; };
  }, [allocationId]);

  function openManage(a) { setActionError(""); setTransferMode(false); setDestId(""); setNotice(""); navigate(`/allocations/${a.id}`); }
  function closeManage() { setActionError(""); setTransferMode(false); setDestId(""); navigate("/allocations"); }

  async function startTransfer() {
    if (!selected) return;
    setTransferMode(true);
    setActionError("");
    setDestRooms([]);
    setDestId("");
    setDestLoading(true);
    try {
      const firstHostelPage = await getHostels({ page: 1, page_size: 100 });
      const hostels = [...(firstHostelPage.results || [])];
      const hostelPages = Math.ceil((firstHostelPage.count || hostels.length) / 100);
      for (let page = 2; page <= hostelPages; page += 1) {
        const nextPage = await getHostels({ page, page_size: 100 });
        hostels.push(...(nextPage.results || []));
      }

      const roomsByHostel = await Promise.all(hostels.map(async (hostel) => {
        const firstRoomPage = await getRooms({ hostel_id: hostel.id, status: "available", page: 1, page_size: 100 });
        const rooms = [...(firstRoomPage.results || [])];
        const roomPages = Math.ceil((firstRoomPage.count || rooms.length) / 100);
        for (let page = 2; page <= roomPages; page += 1) {
          const nextPage = await getRooms({ hostel_id: hostel.id, status: "available", page, page_size: 100 });
          rooms.push(...(nextPage.results || []));
        }
        return rooms.map((room) => ({ ...room, hostel_name: room.hostel_name || hostel.name }));
      }));

      setDestRooms(roomsByHostel.flat()
        .filter((room) => String(room.id) !== String(selected.room_id))
        .sort((a, b) => `${a.hostel_name} ${a.number}`.localeCompare(`${b.hostel_name} ${b.number}`, undefined, { numeric: true })));
    } catch (e) { setActionError(e?.message || "Could not load destination rooms."); }
    finally { setDestLoading(false); }
  }

  async function doTransfer() {
    if (!selected || !destId || busy) return;
    setBusy(true); setActionError("");
    try {
      const res = await transfer(selected.id, destId);
      setNotice(`Transferred ${selected.student_name} to Room ${res?.allocation?.room_number || ""}.`);
      setTransferMode(false);
      await load();
      if (res?.allocation?.id) navigate(`/allocations/${res.allocation.id}`);
    } catch (e) { setActionError(e?.payload?.detail || e?.message || "Transfer failed."); }
    finally { setBusy(false); }
  }

  async function doCheckout() {
    if (!selected || busy) return;
    if (!window.confirm(`Check out ${selected.student_name} from Room ${selected.room_number}? This will release one space.`)) return;
    setBusy(true); setActionError("");
    try {
      await checkout(selected.id);
      setNotice(`${selected.student_name} was checked out.`);
      await load();
      closeManage();
    } catch (e) { setActionError(e?.payload?.detail || e?.message || "Checkout failed."); }
    finally { setBusy(false); }
  }

  return (
    <div>
      <PageHeading kicker="Assignments" title="Allocations" subtitle="Review active stays, transfer residents, and check students out." />
      {notice ? <div className="banner banner-success" role="status" style={{ marginBottom: 16 }}>{notice}</div> : null}
      <div className="panel">
        <div className="panel-head">
          <div>
            <h2 className="panel-title">Allocation records</h2>
            <p className="panel-sub">Active and historical stays.</p>
          </div>
          <div className="filter-pills">
            <button className={`pill ${status === "active" ? "active" : ""}`} onClick={() => setStatus("active")}>Active</button>
            <button className={`pill ${status === "ended" ? "active" : ""}`} onClick={() => setStatus("ended")}>History</button>
          </div>
        </div>
        <div style={{ padding: 20, borderBottom: "1px solid var(--line)" }}>
          <div className="toolbar" style={{ marginBottom: 0 }}>
            <div className="field grow">
              <label className="label" htmlFor="alloc-q">Search</label>
              <div className="search-wrap">
                <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
                <input id="alloc-q" className="input" placeholder="Student name, number, or room" value={q} onChange={(e) => setQ(e.target.value)} />
              </div>
            </div>
          </div>
        </div>
        {error ? <div style={{ padding: 20 }}><div className="banner banner-error" role="alert"><div>{error}</div><button className="btn btn-secondary btn-sm" onClick={load}>Retry</button></div></div> : null}
        {loading ? <p className="loading" style={{ padding: 20 }} role="status">Loading allocations…</p> : null}
        {!loading && data ? (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Student</th><th>Room</th><th>Start</th><th>End</th><th>Status</th><th></th></tr></thead>
              <tbody>
                {(data.results || []).map((a) => (
                  <tr key={a.id}>
                    <td><div style={{ fontWeight: 600 }}>{a.student_name}</div><div className="muted mono" style={{ fontSize: 12, marginTop: 2 }}>{a.student_no}</div></td>
                    <td>{a.hostel_name} · {a.room_number}</td>
                    <td className="num">{formatDate(a.start_date)}</td>
                    <td className="num">{a.end_date ? formatDate(a.end_date) : <span className="muted">Active</span>}</td>
                    <td><StatusBadge status={a.status} /></td>
                    <td style={{ textAlign: "right" }}>{a.status === "active" ? <button className="btn btn-secondary btn-sm" onClick={() => openManage(a)}>Manage</button> : <span className="muted" style={{ fontSize: 12 }}>—</span>}</td>
                  </tr>
                ))}
                {(data.results || []).length === 0 ? <tr><td colSpan="6"><div className="empty"><div className="empty-title">No allocations found</div><p>{status === "active" ? "Active stays will appear here." : "Ended stays will appear here."}</p></div></td></tr> : null}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>

      {selected && allocationId ? (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Manage allocation">
          <div className="modal">
            <div className="modal-head">
              <div className="page-kicker">Allocation #{selected.id}</div>
              <h2 className="modal-title">Manage stay</h2>
            </div>
            <div className="modal-body">
              <div className="confirm-box">
                <div className="confirm-row"><span className="k">Student</span><span className="v">{selected.student_name}</span></div>
                <div className="confirm-row"><span className="k">Student number</span><span className="v mono">{selected.student_no}</span></div>
                <div className="confirm-row"><span className="k">Current room</span><span className="v">{selected.hostel_name} · Room {selected.room_number}</span></div>
                <div className="confirm-row"><span className="k">Start</span><span className="v">{formatDate(selected.start_date)}</span></div>
                <div className="confirm-row"><span className="k">Status</span><span className="v"><StatusBadge status={selected.status} /></span></div>
              </div>
              {actionError ? <div className="banner banner-error" role="alert" style={{ marginTop: 14 }}>{actionError}</div> : null}
              {transferMode ? (
                <div style={{ marginTop: 16 }}>
                  <div className="field">
                    <label className="label" htmlFor="dest-room">Transfer to room</label>
                    <select id="dest-room" className="select" value={destId} onChange={(e) => setDestId(e.target.value)} disabled={destLoading || destRooms.length === 0}>
                      <option value="">{destLoading ? "Loading available rooms…" : destRooms.length ? "Select an available room" : "No available destination rooms"}</option>
                      {destRooms.map((r) => <option key={r.id} value={r.id}>{r.hostel_name} · Room {r.number} ({Math.max(0, r.capacity - r.occupied)} free)</option>)}
                    </select>
                  </div>
                  <p className="field-hint" style={{ marginTop: 8 }} role="status" aria-live="polite">
                    {destLoading
                      ? "Loading available rooms…"
                      : destRooms.length
                        ? `Choose an available room in any hostel. ${destRooms.length} destination room${destRooms.length === 1 ? " is" : "s are"} available.`
                        : actionError
                          ? "Could not load destination rooms."
                          : "No available destination rooms."}
                  </p>
                </div>
              ) : null}
              {!can(account, "allocations.write") ? <p className="field-hint" style={{ marginTop: 14 }}>You do not have permission to change allocations.</p> : null}
            </div>
            <div className="modal-foot">
              <button className="btn btn-secondary" onClick={closeManage}>Close</button>
              {can(account, "allocations.write") && selected.status === "active" && !transferMode ? (
                <>
                  <button className="btn btn-secondary" onClick={startTransfer} disabled={busy}>Transfer</button>
                  <button className="btn btn-danger" onClick={doCheckout} disabled={busy}>{busy ? "Working…" : "Check out"}</button>
                </>
              ) : null}
              {can(account, "allocations.write") && selected.status === "active" && transferMode ? (
                <button className="btn btn-primary" onClick={doTransfer} disabled={busy || destLoading || !destId}>{busy ? "Saving…" : "Confirm transfer"}</button>
              ) : null}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
