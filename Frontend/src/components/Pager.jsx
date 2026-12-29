export default function Pager({ page, totalPages, onPage }) {
  if (!totalPages || totalPages <= 1) return null;
  return (
    <div className="pager">
      <div className="pager-info">Page {page} of {totalPages}</div>
      <div className="pager-actions">
        <button className="btn btn-secondary btn-sm" onClick={() => onPage(page - 1)} disabled={page <= 1}>Previous</button>
        <button className="btn btn-secondary btn-sm" onClick={() => onPage(page + 1)} disabled={page >= totalPages}>Next</button>
      </div>
    </div>
  );
}
