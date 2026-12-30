import { useEffect, useState } from "react";
import { getStudents } from "../../api/housing";
import SearchField from "../../components/SearchField";
import PersonRow from "../../components/PersonRow";
import Pager from "../../components/Pager";

const PAGE_SIZE = 7;

export function useCandidates(q, page) {
  const [students, setStudents] = useState([]);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadStudents() {
      setLoading(true);
      setError("");

      try {
        const response = await getStudents({
          q,
          page,
          page_size: PAGE_SIZE,
          is_active: "true",
          assigned: "false",
        });

        if (cancelled) return;

        setStudents(response.results || []);
        setTotalPages(
          Math.max(1, Math.ceil((response.count || 0) / PAGE_SIZE))
        );
      } catch (err) {
        if (!cancelled) {
          setStudents([]);
          setError(err.message || "Unable to load students.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadStudents();

    return () => {
      cancelled = true;
    };
  }, [q, page]);

  return { students, totalPages, loading, error };
}

export default function StudentPicker({ value, onSelect }) {
  const [query, setQuery] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearchQuery(query);
      setPage(1);
    }, 250);

    return () => clearTimeout(timer);
  }, [query]);

  const { students, totalPages, loading, error } =
    useCandidates(searchQuery, page);

  const selectedId =
    value && typeof value === "object" ? value.id : value;

  return (
    <section className="student-picker">
      <SearchField
        label="Search available students"
        value={query}
        onChange={setQuery}
      />

      {loading && <p>Loading students...</p>}

      {error && <p role="alert">{error}</p>}

      {!loading && !error && students.length === 0 && (
        <p>No available students found.</p>
      )}

      {!loading &&
        students.map((student) => (
          <PersonRow key={student.id} student={student}>
            <label>
              <input
                type="radio"
                name="selected-student"
                checked={Number(selectedId) === Number(student.id)}
                onChange={() => onSelect(student)}
              />
              Select
            </label>
          </PersonRow>
        ))}

      <Pager
        page={page}
        totalPages={totalPages}
        onPage={setPage}
      />
    </section>
  );
}