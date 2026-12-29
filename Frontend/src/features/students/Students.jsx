import { useEffect, useState } from "react";
import PageHeading from "../../components/PageHeading.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";
import { getStudents, createStudent } from "../../api/housing.js";
import { can } from "../auth/session.js";

export default function Students({ account }) {
  const [q, setQ] = useState("");
  const [assigned, setAssigned] = useState("all");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ student_no: "", full_name: "" });
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const params = { q, page: 1, page_size: 20, is_active: "true" };
      if (assigned === "false") params.assigned = "false";
      if (assigned === "true") params.assigned = "true";
      setData(await getStudents(params));
    } catch (e) {
      setError(e?.message || "Could not load students.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [q, assigned]);

  async function submit(e) {
    e.preventDefault();
    setFormError("");
    if (!form.student_no.trim() || !form.full_name.trim()) {
      setFormError("Student number and full name are required.");
      return;
    }
    setSaving(true);
    try {
      await createStudent({ student_no: form.student_no.trim(), full_name: form.full_name.trim() });
      setNotice(`Registered ${form.full_name.trim()}.`);
      setForm({ student_no: "", full_name: "" });
      setShowForm(false);
      await load();
    } catch (err) {
      setFormError(err?.message || "Could not register student.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <PageHeading
        kicker="People"
        title="Students"
        subtitle="Find students, check assignment status, and register new residents."
        actions={can(account, "students.write") ? <button className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>{showForm ? "Close form" : "Register student"}</button> : null}
      />

      {notice ? <div className="banner banner-success" role="status" style={{ marginBottom: 16 }}>{notice}</div> : null}

      {showForm ? (
        <div className="panel panel-pad" style={{ marginBottom: 20 }}>
          <h2 className="panel-title" style={{ marginBottom: 6 }}>Register student</h2>
          <p className="panel-sub" style={{ marginBottom: 18 }}>Add a student record. You can assign a room after registration.</p>
          {formError ? <div className="banner banner-error" role="alert" style={{ marginBottom: 14 }}>{formError}</div> : null}
          <form onSubmit={submit} noValidate>
            <div className="form-grid">
              <div className="field">
                <label className="label" htmlFor="student_no">Student number</label>
                <input id="student_no" className="input" value={form.student_no} onChange={(e) => setForm((f) => ({ ...f, student_no: e.target.value }))} placeholder="e.g. ST-26-042" />
              </div>
              <div className="field">
                <label className="label" htmlFor="full_name">Full name</label>
                <input id="full_name" className="input" value={form.full_name} onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))} placeholder="Student full name" />
              </div>
            </div>
            <div className="form-actions">
              <button type="button" className="btn btn-secondary" onClick={() => setShowForm(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? "Saving…" : "Save student"}</button>
            </div>
          </form>
        </div>
      ) : null}

      <div className="panel">
        <div className="panel-head">
          <div>
            <h2 className="panel-title">Student directory</h2>
            <p className="panel-sub">Search by name or student number.</p>
          </div>
        </div>
        <div style={{ padding: 20, borderBottom: "1px solid var(--line)" }}>
          <div className="toolbar" style={{ marginBottom: 0 }}>
            <div className="field grow">
              <label className="label" htmlFor="student-search">Search</label>
              <div className="search-wrap">
                <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
                <input id="student-search" className="input" placeholder="Name or student number" value={q} onChange={(e) => setQ(e.target.value)} />
              </div>
            </div>
            <div className="field">
              <label className="label" htmlFor="assigned-filter">Assignment</label>
              <select id="assigned-filter" className="select" value={assigned} onChange={(e) => setAssigned(e.target.value)}>
                <option value="all">All students</option>
                <option value="false">Needs room</option>
                <option value="true">Assigned</option>
              </select>
            </div>
          </div>
        </div>

        {error ? <div style={{ padding: 20 }}><div className="banner banner-error" role="alert"><div>{error}</div><button className="btn btn-secondary btn-sm" onClick={load}>Retry</button></div></div> : null}
        {loading ? <p className="loading" style={{ padding: 20 }} role="status">Loading students…</p> : null}

        {!loading && data ? (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Student no.</th>
                  <th>Current room</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {(data.results || []).map((s) => (
                  <tr key={s.id}>
                    <td><div style={{ fontWeight: 600 }}>{s.full_name}</div></td>
                    <td className="num">{s.student_no}</td>
                    <td>{s.current_allocation ? `${s.current_allocation.hostel_name} · Room ${s.current_allocation.room_number}` : <span className="muted">No room assigned</span>}</td>
                    <td>{s.current_allocation ? <StatusBadge status="active" /> : <span className="badge badge-neutral">Needs room</span>}</td>
                  </tr>
                ))}
                {(data.results || []).length === 0 ? (
                  <tr><td colSpan="4"><div className="empty"><div className="empty-title">No students found</div><p>Try a different search or filter.</p></div></td></tr>
                ) : null}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>
    </div>
  );
}
