from django.db.models import Count, Q

from housing.exceptions import DataIntegrityIssue
from housing.models import Room


def room_balances():
    active = Q(allocations__ended_at__isnull=True)
    return (
        Room.objects.select_related("hostel")
        .annotate(occupied=Count("allocations", filter=active))
        .order_by("hostel__code", "floor", "number", "pk")
    )


def percent(occupied, usable):
    if not usable:
        return None
    return (200 * occupied + usable) // (2 * usable)


def balance(room):
    occupied = room.occupied
    if not room.is_open:
        if occupied:
            raise DataIntegrityIssue(
                context={"room_id": room.pk, "occupied": occupied, "is_open": False}
            )
        occupied = 0
        available = 0
        status = "maintenance"
    else:
        if occupied > room.capacity:
            raise DataIntegrityIssue(
                context={
                    "room_id": room.pk,
                    "occupied": occupied,
                    "capacity": room.capacity,
                    "is_open": True,
                }
            )
        available = room.capacity - occupied
        status = "full" if available == 0 else "available"
    return {
        "id": room.pk,
        "hostel_id": room.hostel_id,
        "hostel_name": room.hostel.name,
        "number": room.number,
        "floor": room.floor,
        "capacity": room.capacity,
        "is_open": room.is_open,
        "occupied": occupied,
        "available": available,
        "status": status,
    }


def summarize(rooms):
    rooms = list(rooms)
    status_counts = {"available": 0, "full": 0, "maintenance": 0, "all": len(rooms)}
    physical = 0
    closed = 0
    occupied_total = 0
    available_total = 0
    for room in rooms:
        row = balance(room)
        physical += room.capacity
        if not room.is_open:
            closed += room.capacity
        occupied_total += row["occupied"]
        available_total += row["available"]
        status_counts[row["status"]] += 1
    usable = physical - closed
    summary = {
        "room_count": len(rooms),
        "physical_beds": physical,
        "total_beds": physical,
        "usable_beds": usable,
        "usable_capacity": usable,
        "occupied_beds": occupied_total,
        "occupied": occupied_total,
        "available_beds": available_total,
        "available": available_total,
        "free_spaces": available_total,
        "closed_beds": closed,
        "closed_rooms": status_counts["maintenance"],
        "occupancy_percent": percent(occupied_total, usable),
    }
    return {"summary": summary, "status_counts": status_counts}


def hostel_balance(hostel, rooms):
    info = summarize(rooms)
    summary = info["summary"]
    status_counts = info["status_counts"]
    return {
        "id": hostel.pk,
        "code": hostel.code,
        "name": hostel.name,
        "floors": sorted({room.floor for room in rooms}),
        "room_count": summary["room_count"],
        "unavailable_rooms": status_counts["maintenance"],
        "usable_capacity": summary["usable_beds"],
        "free_spaces": summary["available_beds"],
        "summary": summary,
        "status_counts": status_counts,
    }
