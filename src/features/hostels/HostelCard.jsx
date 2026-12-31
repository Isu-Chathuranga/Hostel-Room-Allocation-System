import StatusBadge from '../../components/StatusBadge.jsx'

export function cardCounts(hostel) {
  return {
    free: hostel.summary.available_beds,
    closedRooms: hostel.status_counts.maintenance ?? 0,
    rooms: hostel.summary.room_count,
  }
}

export default function HostelCard({ hostel, onOpen }) {
  const { free, closedRooms, rooms } = cardCounts(hostel)
  return (
    <article className="hostel-card" aria-label={hostel.name}>
      <h2>{hostel.name}</h2>
      <p>{hostel.code} · {hostel.floors.length ? `Floors ${hostel.floors.join(', ')}` : 'No floors yet'}</p>
      <ul>
        <li>{rooms} rooms</li>
        <li>{free} free beds</li>
        <li><StatusBadge label={`${closedRooms} in maintenance`} tone="maintenance" /></li>
      </ul>
      <button type="button" onClick={() => onOpen(hostel)}>View rooms</button>
    </article>
  )
}