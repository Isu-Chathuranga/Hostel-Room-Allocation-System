import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import PageHeading from "../../components/PageHeading.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";
import Pager from "../../components/Pager.jsx";
import {
  getStudents,
  createStudent,
  getStudent,
} from "../../api/housing.js";
import { pageInfo } from "../../api/query.js";
import { can } from "../auth/session.js";
import RecordForm from "../../components/RecordForm.jsx";

const PAGE_SIZE = 7;

export function studentRange(count, page) {
  const info = pageInfo(count, page, PAGE_SIZE);
  return `${info.start}–${info.end} of ${info.count}`;
}

export default function Students({ account }) {
  const [searchParams, setSearchParams] = useSearchParams();

  const q = searchParams.get("q") || "";
  const assigned = searchParams.get("assigned") || "all";
  const isActive = searchParams.get("is_active") || "true";
  const page = Math.max(1, Number(searchParams.get("page")) || 1);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    student_no: "",
    full_name: "",
  });
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [notice, setNotice] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  function updateParams(changes, resetPage = false) {
    const next = new URLSearchParams(searchParams);

    Object.entries(changes).forEach(([key, value]) => {
      if (value === undefined || value === null || value === "") {
        next.delete(key);
      } else {
        next.set(key, String(value));
      }
    });

    if (resetPage) next.set("page", "1");

    setSearchParams(next);
  }

  useEffect(() => {
    let cancelled = false;

    const timer = setTimeout(async () => {
      setLoading(true);
      setError("");
      setData(null);

      const params = {
        q,
        page,
        page_size: PAGE_SIZE,
      };

      if (isActive !== "all") params.is_active = isActive;
      if (assigned !== "all") params.assigned = assigned;

      try {
        const result = await getStudents(params, { strict: true });

        if (!cancelled) {
          setData(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err?.message || "Could not load students.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }, 250);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [q, assigned, isActive, page, refreshKey]);

  async function submit(e) {
    e.preventDefault();
    setFormError("");
    setNotice("");

    const nextErrors = {};

    if (!form.student_no.trim()) {
      nextErrors.student_no = "Student number is required.";
    }

    if (!form.full_name.trim()) {
      nextErrors.full_name = "Full name is required.";
    }

    setFieldErrors(nextErrors);

    if (Object.keys(nextErrors).length > 0) {
      setFormError("Please complete the required fields.");
      return;
    }

    setSaving(true);

    try {
      const saved = await createStudent(
        {
          student_no: form.student_no.trim(),
          full_name: form.full_name.trim(),
        },
        { strict: true }
      );

      const savedStudent = await getStudent(saved.id, { strict: true });

      setNotice(`Registered ${savedStudent.full_name}.`);
      setForm({ student_no: "", full_name: "" });
      setShowForm(false);

      updateParams({ page: "1" });
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setFormError(err?.message || "Could not register student.");
    } finally {
      setSaving(false);
    }
  }

  const info = pageInfo(data?.count || 0, page, PAGE_SIZE);

  return (
    <div>
      <PageHeading
        kicker="People"
        title="Students"
        subtitle="Find students, check assignment status, and register new residents."
        actions={
          can(account, "students.write") ? (
            <button
              className="btn btn-primary"
              onClick={() => setShowForm((v) => !v)}
            >
              {showForm ? "Close form" : "Register student"}
            </button>
          ) : null
        }
      />

      {notice ? (
        <div
          className="banner banner-success"
          role="status"
          style={{ marginBottom: 16 }}
        >
          {notice}
        </div>
      ) : null}

      {showForm ? (
        <div className="panel panel-pad" style={{ marginBottom: 20 }}>
          <h2 className="panel-title" style={{ marginBottom: 6 }}>
            Register student
          </h2>

          <p className="panel-sub" style={{ marginBottom: 18 }}>
            Add a student record. You can assign a room after registration.
          </p>

          {formError ? (
            <div
              className="banner banner-error"
              role="alert"
              style={{ marginBottom: 14 }}
            >
              {formError}
            </div>
          ) : null}

          <RecordForm
            onSubmit={submit}
            busy={saving}
            errors={fieldErrors}
          >
            <div className="form-grid">
              <div className="field">
                <label className="label" htmlFor="student_no">
                  Student number
                </label>

                {fieldErrors.student_no ? (
                  <span className="field-error" role="alert">
                    {fieldErrors.student_no}
                  </span>
                ) : null}

                <input
                  id="student_no"
                  name="student_no"
                  className="input"
                  aria-invalid={Boolean(fieldErrors.student_no)}
                  value={form.student_no}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      student_no: e.target.value,
                    }))
                  }
                  placeholder="e.g. ST-26-042"
                  disabled={saving}
                />
              </div>

              <div className="field">
                <label className="label" htmlFor="full_name">
                  Full name
                </label>

                {fieldErrors.full_name ? (
                  <span className="field-error" role="alert">
                    {fieldErrors.full_name}
                  </span>
                ) : null}

                <input
                  id="full_name"
                  name="full_name"
                  className="input"
                  aria-invalid={Boolean(fieldErrors.full_name)}
                  value={form.full_name}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      full_name: e.target.value,
                    }))
                  }
                  placeholder="Student full name"
                  disabled={saving}
                />
              </div>
            </div>
            <div className="form-actions">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setShowForm(false)}
                disabled={saving}
              >
                Cancel
              </button>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={saving}
              >
                {saving ? "Saving..." : "Save student"}
              </button>
            </div>
          </RecordForm>
        </div>
      ) : null}

      <div className="panel">
        <div className="panel-head">
          <div>
            <h2 className="panel-title">Student directory</h2>
            <p className="panel-sub">
              Search by name or student number.
            </p>
          </div>
        </div>

        <div
          style={{
            padding: 20,
            borderBottom: "1px solid var(--line)",
          }}
        >
          <div className="toolbar" style={{ marginBottom: 0 }}>
            <div className="field grow">
              <label className="label" htmlFor="student-search">
                Search
              </label>

              <div className="search-wrap">
                <svg
                  className="search-icon"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <circle cx="11" cy="11" r="7" />
                  <path d="m20 20-3.5-3.5" />
                </svg>

                <input
                  id="student-search"
                  className="input"
                  placeholder="Name or student number"
                  value={q}
                  onChange={(e) =>
                    updateParams({ q: e.target.value }, true)
                  }
                />
              </div>
            </div>

            <div className="field">
              <label className="label" htmlFor="assigned-filter">
                Assignment
              </label>

              <select
                id="assigned-filter"
                className="select"
                value={assigned}
                onChange={(e) =>
                  updateParams({ assigned: e.target.value }, true)
                }
              >
                <option value="all">All students</option>
                <option value="false">Needs room</option>
                <option value="true">Assigned</option>
              </select>
            </div>

            <div className="field">
              <label className="label" htmlFor="active-filter">
                Student status
              </label>

              <select
                id="active-filter"
                className="select"
                value={isActive}
                onChange={(e) =>
                  updateParams({ is_active: e.target.value }, true)
                }
              >
                <option value="true">Active</option>
                <option value="false">Inactive</option>
                <option value="all">All students</option>
              </select>
            </div>
          </div>
        </div>

        {error ? (
          <div style={{ padding: 20 }}>
            <div className="banner banner-error" role="alert">
              <div>{error}</div>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => setRefreshKey((value) => value + 1)}
              >
                Retry
              </button>
            </div>
          </div>
        ) : null}

        {loading ? (
          <p className="loading" style={{ padding: 20 }} role="status">
            Loading students...
          </p>
        ) : null}

        {!loading && !error && data ? (
          <>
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
                      <td>
                        <div style={{ fontWeight: 600 }}>
                          {s.full_name}
                        </div>
                      </td>

                      <td className="num">{s.student_no}</td>

                      <td>
                        {s.current_allocation ? (
                          `${s.current_allocation.hostel_name} · Room ${s.current_allocation.room_number}`
                        ) : (
                          <span className="muted">
                            No room assigned
                          </span>
                        )}
                      </td>

                      <td>
                        {s.current_allocation ? (
                          <StatusBadge status="active" />
                        ) : (
                          <span className="badge badge-neutral">
                            Needs room
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}

                  {(data.results || []).length === 0 ? (
                    <tr>
                      <td colSpan="4">
                        <div className="empty">
                          <div className="empty-title">
                            No students found
                          </div>
                          <p>Try a different search or filter.</p>
                        </div>
                      </td>
                    </tr>
                  ) : null}
                </tbody>
              </table>
            </div>

            <div style={{ padding: "0 20px" }}>
              <div className="pager-info">
                Showing {studentRange(data.count || 0, info.page)} records
              </div>

              <Pager
                page={info.page}
                totalPages={info.totalPages}
                onPage={(nextPage) =>
                  updateParams({ page: String(nextPage) })
                }
              />
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
}
