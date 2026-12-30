export default function SearchField({ label, value, onChange }) {
  return (
    <label className="search-field">
      <span>{label}</span>
      <input
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Search..."
      />
    </label>
  );
}