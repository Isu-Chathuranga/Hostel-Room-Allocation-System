import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from housing.exceptions import (
    AllocationEnded,
    NotFoundDomainError,
    RoomClosed,
    RoomFull,
    SameRoom,
    StudentAlreadyAllocated,
    StudentInactive,
    ValidationDomainError,
    translate_integrity_error,
)
from housing.models import Allocation, Room, Student
from housing.permissions import allows
from housing.selectors.availability import balance, room_balances

logger = logging.getLogger("housing.allocations")


def require_actor(actor, permission="allocations.write"):
    if actor is None or not getattr(actor, "is_authenticated", False):
        raise ValidationDomainError("An authenticated staff member is required.")
    if not allows(actor, permission):
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied("You do not have permission for this action.")


def positive_id(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationDomainError("Enter a positive ID.", fields={field: ["Enter a positive ID."]})
    return value


def stay(allocation):
    student = allocation.student
    room = allocation.room
    started = allocation.started_at.isoformat() if allocation.started_at else None
    ended = allocation.ended_at.isoformat() if allocation.ended_at else None
    return {
        "id": allocation.pk,
        "student_id": student.pk,
        "student_no": student.student_no,
        "full_name": student.full_name,
        "student_name": student.full_name,
        "room_id": room.pk,
        "room_number": room.number,
        "hostel_id": room.hostel_id,
        "hostel_name": room.hostel.name,
        "started_at": started,
        "ended_at": ended,
        "start_date": started,
        "end_date": ended,
        "status": "active" if allocation.ended_at is None else "ended",
        "assigned_by": allocation.assigned_by_id,
        "ended_by": allocation.ended_by_id,
        "end_reason": allocation.end_reason,
    }


def locked_entities(*, student_id, room_ids, allocation_id=None):
    student = Student.objects.select_for_update().get(pk=student_id)
    rooms = {}
    for room_id in sorted(set(room_ids)):
        rooms[room_id] = Room.objects.select_for_update().get(pk=room_id)
    allocation = None
    if allocation_id is not None:
        allocation = (
            Allocation.objects.select_for_update()
            .select_related("student", "room__hostel")
            .get(pk=allocation_id)
        )
    return student, rooms, allocation


def refreshed_room(room_id):
    return balance(room_balances().get(pk=room_id))


def active_count(room_id):
    return Allocation.objects.filter(room_id=room_id, ended_at__isnull=True).count()


def assign(*, student_id, room_id, actor):
    require_actor(actor)
    student_id = positive_id(student_id, "student_id")
    room_id = positive_id(room_id, "room_id")

    try:
        with transaction.atomic():
            student, rooms, _ = locked_entities(student_id=student_id, room_ids=[room_id])
            room = rooms[room_id]
            active = (
                Allocation.objects.select_for_update()
                .filter(student_id=student.pk, ended_at__isnull=True)
                .first()
            )
            if active is not None:
                raise StudentAlreadyAllocated(context={"allocation_id": active.pk})
            if not student.is_active:
                raise StudentInactive()
            if not room.is_open:
                raise RoomClosed(context={"room_id": room.pk})
            occupied = active_count(room.pk)
            if occupied >= room.capacity:
                raise RoomFull(context={
                    "room_id": room.pk,
                    "capacity": room.capacity,
                    "occupied": occupied,
                    "available": 0,
                })
            saved = Allocation.objects.create(student=student, room=room, assigned_by=actor)
            room_row = refreshed_room(room.pk)
            payload = {"allocation": stay(saved), "rooms": [room_row], "room": room_row}
            transaction.on_commit(
                lambda: logger.info(
                    "action=assign actor_id=%s allocation_id=%s room_id=%s outcome=success",
                    actor.pk, saved.pk, room.pk,
                )
            )
            return payload
    except IntegrityError as exc:
        error = translate_integrity_error(exc)
        if error is None:
            raise
        raise error from exc


def transfer(*, allocation_id, room_id, actor):
    require_actor(actor)
    allocation_id = positive_id(allocation_id, "allocation_id")
    room_id = positive_id(room_id, "room_id")

    source = (
        Allocation.objects.select_related("student", "room")
        .filter(pk=allocation_id)
        .first()
    )
    if source is None:
        raise NotFoundDomainError("Allocation not found.")

    student_id = source.student_id
    source_room_id = source.room_id

    try:
        with transaction.atomic():
            student, rooms, locked = locked_entities(
                student_id=student_id,
                room_ids=[source_room_id, room_id],
                allocation_id=allocation_id,
            )
            if (
                locked.ended_at is not None
                or locked.student_id != student.pk
                or locked.room_id != source_room_id
            ):
                raise AllocationEnded()
            destination = rooms[room_id]
            if room_id == source_room_id:
                raise SameRoom()
            if not destination.is_open:
                raise RoomClosed(context={"room_id": destination.pk})
            occupied = active_count(destination.pk)
            if occupied >= destination.capacity:
                raise RoomFull(context={
                    "room_id": destination.pk,
                    "capacity": destination.capacity,
                    "occupied": occupied,
                    "available": 0,
                })

            moment = timezone.now()
            locked.ended_at = moment
            locked.ended_by = actor
            locked.end_reason = "transfer"
            locked.save(update_fields=["ended_at", "ended_by", "end_reason"])
            created = Allocation.objects.create(
                student=student,
                room=destination,
                started_at=moment,
                assigned_by=actor,
            )
            payload = {
                "previous": stay(locked),
                "allocation": stay(created),
                "rooms": [refreshed_room(source_room_id), refreshed_room(room_id)],
            }
            transaction.on_commit(
                lambda: logger.info(
                    "action=transfer actor_id=%s allocation_id=%s previous_id=%s room_id=%s outcome=success",
                    actor.pk, created.pk, locked.pk, destination.pk,
                )
            )
            return payload
    except IntegrityError as exc:
        error = translate_integrity_error(exc)
        if error is None:
            raise
        raise error from exc


def check_out(*, allocation_id, actor):
    require_actor(actor)
    allocation_id = positive_id(allocation_id, "allocation_id")

    lookup = (
        Allocation.objects.select_related("student", "room")
        .filter(pk=allocation_id)
        .first()
    )
    if lookup is None:
        raise NotFoundDomainError("Allocation not found.")

    try:
        with transaction.atomic():
            _, rooms, locked = locked_entities(
                student_id=lookup.student_id,
                room_ids=[lookup.room_id],
                allocation_id=allocation_id,
            )
            if locked.ended_at is not None:
                raise AllocationEnded()
            room = rooms[lookup.room_id]
            locked.ended_at = timezone.now()
            locked.ended_by = actor
            locked.end_reason = "checkout"
            locked.save(update_fields=["ended_at", "ended_by", "end_reason"])
            room_row = refreshed_room(room.pk)
            payload = {"allocation": stay(locked), "rooms": [room_row], "room": room_row}
            transaction.on_commit(
                lambda: logger.info(
                    "action=checkout actor_id=%s allocation_id=%s room_id=%s outcome=success",
                    actor.pk, locked.pk, room.pk,
                )
            )
            return payload
    except IntegrityError as exc:
        error = translate_integrity_error(exc)
        if error is None:
            raise
        raise error from exc
