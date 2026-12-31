import { pageInfo } from "../api/query.js";

export function rangeLabel(count, page, size) {
  const result = pageInfo(count, page, size);

  return `${result.start}–${result.end} of ${result.count}`;
}

export default function Pager({ count, page, size, totalPages, onPage }) {

  const hasCount = count != null && size > 0;

  const info = hasCount
    ? pageInfo(count, page, size)
    : { page, totalPages };

  if (!hasCount && (!totalPages || totalPages <= 1)) {
    return null;
  }

  return (
    <div className="pager">

      <div className="pager-info">
        {hasCount && (
          <span>
            {rangeLabel(count, info.page, size)} |{" "}
          </span>
        )}

        Page {info.page} of {info.totalPages}
      </div>

      <div className="pager-actions">

        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => onPage(info.page - 1)}
          disabled={info.page <= 1}
          aria-label="Previous page"
        >
          Previous
        </button>

        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => onPage(info.page + 1)}
          disabled={info.page >= info.totalPages}
          aria-label="Next page"
        >
          Next
        </button>

      </div>
    </div>
  );
}