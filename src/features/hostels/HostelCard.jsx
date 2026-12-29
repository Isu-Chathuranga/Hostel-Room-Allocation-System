import StatusBadge from'../../components/StatusBadge.jsx'
export function cardCounts(hostel) {
    return{
        free :hostel.summary.available_beds,
        closedRooms:hostel.status_counts.maintenance,
        rooms:hostel.summary.room_count
    }
}
export function HostelCard({hostel,onOpen}) {
    const{free,closedRooms,rooms}=cardCounts(hostel)//function call
    const{
        usable_beds:usable,
        occupancy_percent:percent
    }=hostel.summary
    return(
     <article ClassName="hostel-card">
        <span className="hostel-code">{hostel.code}</span>
        <h2>{hostel.name}</h2>
        <p>{hostel.floors.length ? `Floors: ${hostel.floors.join(', ')}` : 'No floors yet'}</p>
        <p>{rooms} rooms · {usable} usable beds</p>
        <p>{percent === null ? 'No usable beds' : `${percent}% occupied`}</p>
        <p>{free} free beds <StatusBadge status="available" /></p>
        <p>{closedRooms} closed rooms <StatusBadge status="closed" /></p>
        <button type="button" aria-label={`View rooms in ${hostel.name}`}
         onClick={() => onOpen(hostel)}>View rooms</button>
     </article>

    ) 
} 
