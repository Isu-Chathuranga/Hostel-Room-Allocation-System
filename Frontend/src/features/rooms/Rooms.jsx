import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import PageHeading from "../../components/PageHeading.jsx";
import AvailabilitySummary from "../../components/AvailabilitySummary.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";
import { getHostels, getRoom, getRooms, getStudents, assign } from "../../api/housing.js";
import { can, canAssign } from "../auth/session.js";
import { initials } from "../../api/query.js";

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "available", label: "Available" },
  { value: "full", label: "Full" },
  { value: "maintenance", label: "Closed" },
];

export default function Rooms({ account, assignMode = false }) {
  const navigate = useNavigate();
  const { roomId } = useParams();
  const [sp, setSp] = useSearchParams();
  const hostelId = sp.get("hostel_id") || "1";
  const floor = sp.get("floor") || "2";
  const status = sp.get("status") || "";
  const [hostels, setHostels] = useState([]);
  const [board, setBoard] = useState(null);
  const [boardError, setBoardError] = useState("");
  const [loadingBoard, setLoadingBoard] = useState(true);
  const [detail, setDetail] = useState(null);
  const [detailError, setDetailError] = useState("");
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [notice, setNotice] = useState("");

  const [assignOpen, setAssignOpen] = useState(false);
  const [step, setStep] = useState("pick");
  const [eligible, setEligible] = useState([]);
  const [eligibleLoading, setEligibleLoading] = useState(false);
  const [eligibleQ, setEligibleQ] = useState("");
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [submitError, setSubmitError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const selectedId = roomId ? String(roomId) : "";

  useEffect(() => {
    getHostels({ page_size: 50 }).then((d) => setHostels(d.results || [])).catch(() => {});
  }, []);

  async function loadBoard() {
    setLoadingBoard(true);
    setBoardError("");
    try {
      const data = await getRooms({ hostel_id: hostelId, floor, status, page: 1, page_size: 50 });
      setBoard(data);
    } catch (e) {
      setBoardError(e?.message || "Could not load rooms.");
    } finally {
      setLoadingBoard(false);
    }
  }

  useEffect(() => { loadBoard(); }, [hostelId, floor, status]);

  useEffect(() => {
    let ignore = false;
    async function loadDetail() {
      if (!selectedId) { setDetail(null); setDetailError(""); return; }
      setLoadingDetail(true);
      setDetailError("");
      try {
        const data = await getRoom(selectedId);
        if (!ignore) setDetail(data);
      } catch (e) {
        if (!ignore) { setDetail(null); setDetailError(e?.message || "Could not load room."); }
      } finally {
        if (!ignore) setLoadingDetail(false);
      }
    }
    loadDetail();
    return () => { ignore = true; };
  }, [selectedId]);

  useEffect(() => {
    if (assignMode && selectedId) openAssign();
  }, [assignMode, selectedId]);

  function updateParams(next) {
    const n = new URLSearchParams(sp);
    Object.entries(next).forEach(([k, v]) => {
      if (v === undefined || v === null || v === "") n.delete(k); else n.set(k, String(v));
    });
    setSp(n);
  }

  function selectRoom(id) {
    setNotice("");
    setResult(null);
    setAssignOpen(false);
    setStep("pick");
    setSubmitError("");
    navigate(`/rooms/${id}?hostel_id=${hostelId}&floor=${floor}${status ? `&status=${status}` : ""}`);
  }

  function backToBoard() {
    setAssignOpen(false);
    setStep("pick");
    setSelectedStudent(null);
    setSubmitError("");
    setResult(null);
    navigate(`/rooms?hostel_id=${hostelId}&floor=${floor}${status ? `&status=${status}` : ""}`);
  }

  async function openAssign() {
    if (!detail) return;
    setAssignOpen(true);
    setStep("pick");
    setSelectedStudent(null);
    setSubmitError("");
    setResult(null);
    setEligibleLoading(true);
    try {
      const data = await getStudents({ assigned: "false", is_active: "true", q: eligibleQ, page: 1, page_size: 20 });
      setEligible(data.results || []);
    } catch (e) {
      setEligible([]);
      setSubmitError(e?.message || "Could not load eligible students.");
    } finally {
      setEligibleLoading(false);
    }
  }

  useEffect(() => {
    if (!assignOpen || step !== "pick") return;
    const t = setTimeout(async () => {
      setEligibleLoading(true);
      try {
        const data = await getStudents({ assigned: "false", is_active: "true", q: eligibleQ, page: 1, page_size: 20 });
        setEligible(data.results || []);
        setSelectedStudent((prev) => prev && data.results?.some((s) => s.id === prev.id) ? prev : null);
      } catch { /* keep current */ }
      finally { setEligibleLoading(false); }
    }, 250);
    return () => clearTimeout(t);
  }, [eligibleQ, assignOpen, step]);

  async function confirmAssign() {
    if (!selectedStudent || !detail || submitting) return;
    setSubmitting(true);
    setSubmitError("");
    try {
      const fresh = await getRoom(detail.id);
      if (!fresh.is_open || (fresh.available ?? (fresh.capacity - fresh.occupied)) <= 0) {
        setDetail(fresh);
        setStep("conflict");
        setSubmitError(fresh.is_open ? "This room was filled by another user." : "This room is now closed.");
        await loadBoard();
        return;
      }
      const res = await assign(selectedStudent.id, detail.id);
      setResult(res);
      setStep("done");
      setNotice(`Assigned ${selectedStudent.full_name} to Room ${detail.number}.`);
      await loadBoard();
      const refreshed = await getRoom(detail.id);
      setDetail(refreshed);
    } catch (e) {
      const code = e?.payload?.code;
      if (code === "room_full" || code === "room_closed") {
        setStep("conflict");
        setSubmitError(code === "room_full" ? "This room was filled by another user. Choose another room." : "This room is closed. Choose another room.");
        try { setDetail(await getRoom(detail.id)); } catch {}
        loadBoard();
      } else if (code === "student_already_allocated") {
        setSubmitError("This student already has an active allocation.");
      } else {
        setSubmitError(e?.message || "Could not save allocation.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  const rooms = board?.results || [];
  const selectedHostel = hostels.find((h) => String(h.id) === String(hostelId));
  const floors = [1, 2, 3];
  const floorSummary = board?.summary;
  const canWriteAlloc = can(account, "allocations.write");

  return (
    <div>
      <PageHeading
        kicker="Room management"
        title="Rooms"
        subtitle={selectedHostel ? `${selectedHostel.name} room availability and assignments.` : "Manage room availability and assignments."}
      />

      {notice ? <div className="banner banner-success" role="status" style={{ marginBottom: 16 }}>{notice}</div> : null}

      <div className="rooms-layout">
        <section className="room-board">
          <div className="panel panel-pad" style={{ marginBottom: 18 }}>
            <div className="board-toolbar">
              <div className="board-filters">
                <div className="field" style={{ minWidth: 220 }}>
                  <label className="label" htmlFor="hostel">Hostel</label>
                  <select id="hostel" className="select" value={hostelId} onChange={(e) => { updateParams({ hostel_id: e.target.value, floor: "1" }); backToBoard(); }}>
                    {(hostels.length ? hostels : [{ id: 1, name: "Mahaweli Hall" }, { id: 2, name: "Kelani Hall" }]).map((h) => (
                      <option key={h.id} value={h.id}>{h.name}</option>
                    ))}
                  </select>
                </div>
                <div className="field" style={{ minWidth: 140 }}>
                  <label className="label" htmlFor="floor">Floor</label>
                  <select id="floor" className="select" value={floor} onChange={(e) => updateParams({ floor: e.target.value })}>
                    {floors.map((f) => <option key={f} value={f}>Floor {f}</option>)}
                  </select>
                </div>
              </div>
              <div className="filter-pills" aria-label="Room status filter">
                {STATUS_TABS.map((t) => (
                  <button key={t.value || "all"} className={`pill ${status === t.value ? "active" : ""}`} onClick={() => updateParams({ status: t.value })}>
                    {t.label}{board?.status_counts ? ` (${t.value === "" ? board.status_counts.all : board.status_counts[t.value] ?? 0})` : ""}
                  </button>
                ))}
              </div>
            </div>
            {floorSummary ? <AvailabilitySummary summary={floorSummary} title="Floor availability" /> : null}
          </div>

          {boardError ? <div className="banner banner-error" role="alert"><div>{boardError}</div><button className="btn btn-secondary btn-sm" onClick={loadBoard}>Retry</button></div> : null}
          {loadingBoard ? <p className="loading" role="status">Loading rooms…</p> : null}

          {!loadingBoard && !boardError ? (
            <div className="room-grid" aria-label="Rooms">
              {rooms.map((room) => {
                const r = { ...room };
                const isClosed = !r.is_open || r.status === "maintenance" || r.status === "closed";
                const isFull = !isClosed && Number(r.occupied) >= Number(r.capacity);
                const state = isClosed ? "closed" : isFull ? "full" : "available";
                const label = state === "closed" ? "Closed" : state === "full" ? "Full" : "Available";
                const count = Number(r.capacity || 0);
                const occ = Number(r.occupied || 0);
                return (
                  <button
                    key={r.id}
                    className={`room-tile ${String(r.id) === selectedId ? "selected" : ""}`}
                    onClick={() => selectRoom(r.id)}
                    aria-pressed={String(r.id) === selectedId}
                    aria-label={`Room ${r.number}, ${occ} of ${count} occupied, ${label}`}
                  >
                    <div className="room-tile-top">
                      <div className="room-no">{r.number}</div>
                      <div className="room-count">{occ}/{count}</div>
                    </div>
                    <div className={`room-status ${state}`}>{label}</div>
                    <div className="bed-markers" aria-hidden="true">
                      {Array.from({ length: Math.min(count, 8) }).map((_, i) => {
                        const cls = isClosed ? "closed" : i < occ ? "occupied" : "available";
                        return <span key={i} className={`bed ${cls}`} />;
                      })}
                      {count > 8 ? <span className="bed-note">{occ}/{count}</span> : null}
                    </div>
                  </button>
                );
              })}
              {rooms.length === 0 ? <div className="empty" style={{ gridColumn: "1/-1" }}><div className="empty-title">No rooms match these filters</div><p>Try another floor or status.</p></div> : null}
            </div>
          ) : null}
        </section>

        <aside className="panel room-detail" aria-label="Room details">
          {!selectedId ? (
            <div className="detail-empty">Select a room to see residents and assignment options.</div>
          ) : loadingDetail ? (
            <div className="detail-empty">Loading room details…</div>
          ) : detailError ? (
            <div className="detail-empty" role="alert">
              <div style={{ marginBottom: 10, color: "#A33A3A" }}>{detailError}</div>
              <button className="btn btn-secondary btn-sm" onClick={() => selectRoom(selectedId)}>Retry</button>
            </div>
          ) : detail ? (
            <>
              <div className="detail-head">
                <div className="detail-kicker">{detail.hostel_name} · Floor {detail.floor}</div>
                <div className="detail-title">Room {detail.number}</div>
                <div className="detail-meta">
                  <StatusBadge status={!detail.is_open ? "closed" : (detail.occupied >= detail.capacity ? "full" : "available")} />
                  <span className="mono muted" style={{ fontSize: 13 }}>{detail.occupied}/{detail.capacity} occupied</span>
                </div>
              </div>
              <div className="detail-body">
                <div className="detail-section-title">Residents</div>
                <div className="resident-list">
                  {(detail.residents || detail.residents_page?.results || []).length === 0 ? (
                    <div className="muted" style={{ fontSize: 14 }}>No residents assigned.</div>
                  ) : (detail.residents || detail.residents_page?.results || []).map((r) => (
                    <div className="resident" key={r.id || r.student_no}>
                      <div className="resident-avatar" aria-hidden="true">{initials(r.full_name)}</div>
                      <div>
                        <div className="resident-name">{r.full_name}</div>
                        <div className="resident-id">{r.student_no}</div>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="detail-note">
                  {!detail.is_open
                    ? "This room is closed for maintenance and cannot accept new assignments."
                    : detail.occupied >= detail.capacity
                      ? "This room is full. Transfer or check out a resident before assigning another student."
                      : `${detail.capacity - detail.occupied} space(s) available for assignment.`}
                </div>
              </div>
              <div className="detail-actions">
                {canAssign(account, detail) ? (
                  <button className="btn btn-primary" onClick={openAssign}>Assign student</button>
                ) : (
                  <button className="btn btn-primary" disabled title={!canWriteAlloc ? "You do not have permission to assign students." : ""}>Assign student</button>
                )}
                <div className={`avail-note ${!detail.is_open ? "closed" : detail.occupied >= detail.capacity ? "full" : ""}`}>
                  {!detail.is_open ? "Unavailable for assignment" : detail.occupied >= detail.capacity ? "No free spaces" : "Ready for assignment"}
                </div>
              </div>
            </>
          ) : null}
        </aside>
      </div>

      {assignOpen && detail ? (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Assign student">
          <div className="modal">
            <div className="modal-head">
              <div className="page-kicker">Mahaweli Hall / Room {detail.number}</div>
              <h2 className="modal-title">
                {step === "done" ? "Room assigned" : step === "review" ? "Review allocation" : step === "conflict" ? "Assignment conflict" : "Assign student"}
              </h2>
            </div>
            <div className="modal-body">
              {step === "pick" ? (
                <>
                  <p style={{ marginBottom: 14 }}>Select an eligible student for Room {detail.number}. Only active students without a current allocation are shown.</p>
                  <div className="field" style={{ marginBottom: 14 }}>
                    <label className="label" htmlFor="student-q">Search student</label>
                    <input id="student-q" className="input" placeholder="Name or student number" value={eligibleQ} onChange={(e) => setEligibleQ(e.target.value)} />
                  </div>
                  {submitError ? <div className="banner banner-error" role="alert" style={{ marginBottom: 12 }}>{submitError}</div> : null}
                  <div style={{ maxHeight: 320, overflow: "auto", paddingRight: 4 }}>
                    {eligibleLoading ? <p className="loading">Loading students…</p> : null}
                    {!eligibleLoading && eligible.length === 0 ? <div className="empty"><div className="empty-title">No eligible students</div><p>Register a student or clear the search.</p></div> : null}
                    {eligible.map((s) => (
                      <button key={s.id} type="button" className={`student-pick ${selectedStudent?.id === s.id ? "selected" : ""}`} onClick={() => setSelectedStudent(s)} aria-pressed={selectedStudent?.id === s.id}>
                        <span className="pick-radio" aria-hidden="true" />
                        <span className="pick-main">
                          <div className="pick-name">{s.full_name}</div>
                          <div className="pick-meta">{s.student_no}</div>
                          <div className="pick-sub">No current room assignment</div>
                        </span>
                      </button>
                    ))}
                  </div>
                </>
              ) : null}

              {step === "review" && selectedStudent ? (
                <>
                  <p>Confirm this allocation. The room will be updated only after the server accepts the request.</p>
                  <div className="confirm-box">
                    <div className="confirm-row"><span className="k">Student</span><span className="v">{selectedStudent.full_name}</span></div>
                    <div className="confirm-row"><span className="k">Student number</span><span className="v mono">{selectedStudent.student_no}</span></div>
                    <div className="confirm-row"><span className="k">Hostel</span><span className="v">{detail.hostel_name}</span></div>
                    <div className="confirm-row"><span className="k">Room</span><span className="v">{detail.number}</span></div>
                    <div className="confirm-row"><span className="k">Occupancy change</span><span className="v">{detail.occupied}/{detail.capacity} → {Math.min(detail.capacity, detail.occupied + 1)}/{detail.capacity}</span></div>
                  </div>
                  {submitError ? <div className="banner banner-error" role="alert" style={{ marginTop: 14 }}>{submitError}</div> : null}
                </>
              ) : null}

              {step === "conflict" ? (
                <>
                  <div className="banner banner-error" role="alert">{submitError || "The room is no longer available."}</div>
                  <p style={{ marginTop: 14 }}>The selected student was kept. Choose another room with available space.</p>
                  {selectedStudent ? <div className="confirm-box"><div className="confirm-row"><span className="k">Student</span><span className="v">{selectedStudent.full_name} <span className="mono" style={{color:"var(--muted)", fontWeight:500}}>({selectedStudent.student_no})</span></span></div></div> : null}
                </>
              ) : null}

              {step === "done" && result ? (
                <>
                  <div className="banner banner-success" role="status">Allocation saved successfully.</div>
                  <div className="confirm-box">
                    <div className="confirm-row"><span className="k">Student</span><span className="v">{result.allocation?.student_name}</span></div>
                    <div className="confirm-row"><span className="k">Room</span><span className="v">{result.allocation?.hostel_name} · {result.allocation?.room_number}</span></div>
                    <div className="confirm-row"><span className="k">Status</span><span className="v">Active</span></div>
                  </div>
                </>
              ) : null}
            </div>
            <div className="modal-foot">
              {step === "pick" ? (
                <>
                  <button className="btn btn-secondary" onClick={() => { setAssignOpen(false); setStep("pick"); }}>Cancel</button>
                  <button className="btn btn-primary" disabled={!selectedStudent} onClick={() => { setSubmitError(""); setStep("review"); }}>Review allocation</button>
                </>
              ) : null}
              {step === "review" ? (
                <>
                  <button className="btn btn-secondary" onClick={() => setStep("pick")} disabled={submitting}>Back</button>
                  <button className="btn btn-primary" onClick={confirmAssign} disabled={submitting}>{submitting ? "Saving…" : "Confirm allocation"}</button>
                </>
              ) : null}
              {step === "conflict" ? (
                <>
                  <button className="btn btn-secondary" onClick={() => { setAssignOpen(false); setStep("pick"); }}>Close</button>
                  <button className="btn btn-primary" onClick={() => { setAssignOpen(false); setStep("pick"); setSelectedStudent(selectedStudent); }}>Choose another room</button>
                </>
              ) : null}
              {step === "done" ? (
                <>
                  <Link className="btn btn-secondary" to="/allocations" onClick={() => setAssignOpen(false)}>View allocations</Link>
                  <button className="btn btn-primary" onClick={() => { setAssignOpen(false); setStep("pick"); setSelectedStudent(null); setResult(null); }}>Done</button>
                </>
              ) : null}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
