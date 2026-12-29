from collections import defaultdict

from housing.models import Hostel
from housing.services.allocations import stay
from .availability import hostel_balance, room_balances, summarize
from .directory import stays, students


def overview():
    rooms = list(room_balances())
    groups = defaultdict(list)
    for room in rooms:
        groups[room.hostel_id].append(room)
    hostels = []
    for hostel in Hostel.objects.order_by("code", "pk"):
        hostels.append(hostel_balance(hostel, groups[hostel.pk]))
    campus = summarize(rooms)
    active_students = students(is_active=True).count()
    unassigned = students(is_active=True, assigned=False).count()
    summary = {
        **campus["summary"],
        "hostel_count": len(hostels),
        "active_students": active_students,
        "needs_room": unassigned,
    }
    return {
        "summary": summary,
        "student_count": active_students,
        "unassigned_count": unassigned,
        "hostels": hostels,
        "recent_allocations": [stay(allocation) for allocation in stays()[:3]],
    }
