export function percent(occupied, usable) {
  if (!usable) return null;
  return Math.round((occupied / usable) * 100);
}

export function roomStatus(room) {
  if (room.is_open === false || room.status === "maintenance" || room.status === "closed") return "closed";
  const occ = Number(room.occupied ?? 0);
  const cap = Number(room.capacity ?? 0);
  if (occ >= cap && cap > 0) return "full";
  return "available";
}

export function statusLabel(status) {
  return { available: "Available", full: "Full", closed: "Closed", maintenance: "Closed" }[status] || status || "";
}

export function pageInfo(count, page, size) {
  const totalPages = Math.max(1, Math.ceil((count || 0) / (size || 1)));
  const safePage = Math.min(Math.max(1, page || 1), totalPages);
  const start = count === 0 ? 0 : (safePage - 1) * size + 1;
  const end = Math.min(safePage * size, count || 0);
  return { page: safePage, totalPages, start, end, count: count || 0, size };
}

export function queryString(params) {
  const sp = new URLSearchParams();
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v === undefined || v === null || v === "") return;
    sp.set(k, String(v));
  });
  const s = sp.toString();
  return s ? `?${s}` : "";
}

export function localDay(iso) {
  if (!iso) return "Active";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "Asia/Colombo" });
}

export function initials(name = "") {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("") || "?";
}

export function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "Asia/Colombo" });
}
