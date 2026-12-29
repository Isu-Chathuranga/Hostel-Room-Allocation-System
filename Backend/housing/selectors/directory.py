from django.db.models import Exists, OuterRef, Prefetch, Q

from housing.models import Allocation, Student


def students(*, q="", is_active=None, assigned=None):
    active = Allocation.objects.filter(ended_at__isnull=True)
    qs = Student.objects.annotate(has_room=Exists(active.filter(student_id=OuterRef("pk"))))
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    if assigned is not None:
        qs = qs.filter(has_room=assigned)
    if q.strip():
        qs = qs.filter(Q(student_no__icontains=q.strip()) | Q(full_name__icontains=q.strip()))
    return qs.order_by("student_no", "pk").prefetch_related(Prefetch(
        "allocations", queryset=active.select_related("room__hostel"), to_attr="active_stays"))


def stays(*, status="active", student_id=None, hostel_id=None, room_id=None, q=""):
    if status not in {"active", "ended", "all"}:
        raise ValueError("Invalid status")
    qs = Allocation.objects.select_related("room__hostel", "student")
    if status != "all":
        qs = qs.filter(ended_at__isnull=(status == "active"))
    for field, value in [("student_id", student_id), ("room__hostel_id", hostel_id),
                         ("room_id", room_id)]:
        if value is not None:
            qs = qs.filter(**{field: value})
    if q.strip():
        qs = qs.filter(Q(student__student_no__icontains=q.strip()) |
                       Q(student__full_name__icontains=q.strip()))
    return qs.order_by("-started_at", "-pk")
