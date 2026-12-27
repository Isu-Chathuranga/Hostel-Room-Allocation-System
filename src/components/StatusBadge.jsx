export default function StatusBadge({ status }) {
  const map = {
    available: { label: "Available", cls: "badge-available" },
    full: { label: "Full", cls: "badge-full" },
    closed: { label: "Closed", cls: "badge-closed" },
    maintenance: { label: "Closed", cls: "badge-closed" },
    active: { label: "Active", cls: "badge-open" },
    ended: { label: "Ended", cls: "badge-neutral" },
  };
  const item = map[status] || { label: status || "Unknown", cls: "badge-neutral" };
  return <span className={`badge ${item.cls}`}>{item.label}</span>;
}
