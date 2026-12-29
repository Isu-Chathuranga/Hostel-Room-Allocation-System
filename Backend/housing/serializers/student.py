from rest_framework import serializers

from .query import StudentQuery, StrictSerializer


class StudentWrite(StrictSerializer):
    student_no = serializers.CharField(max_length=32, trim_whitespace=True, required=False)
    full_name = serializers.CharField(max_length=140, trim_whitespace=True, required=False)
    is_active = serializers.BooleanField(required=False)


def student_detail(student):
    active = getattr(student, "active_stays", None)
    if active is None:
        active = list(
            student.allocations.select_related("room__hostel").filter(ended_at__isnull=True)
        )
    current = active[0] if active else None
    current_allocation = None
    if current is not None:
        current_allocation = {
            "id": current.pk,
            "allocation_id": current.pk,
            "room_id": current.room_id,
            "room_number": current.room.number,
            "hostel_id": current.room.hostel_id,
            "hostel_name": current.room.hostel.name,
        }
    return {
        "id": student.pk,
        "student_no": student.student_no,
        "full_name": student.full_name,
        "is_active": student.is_active,
        "created_at": student.created_at.isoformat() if student.created_at else None,
        "current_allocation": current_allocation,
    }


__all__ = ["StudentQuery", "StudentWrite", "student_detail"]
