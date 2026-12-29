from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from housing.exceptions import (
    CapacityBelowOccupancy,
    DuplicateCode,
    DuplicateRoom,
    IdentifierInUse,
    NotFoundDomainError,
    RecordInUse,
    RoomOccupied,
    ValidationDomainError,
    translate_integrity_error,
)
from housing.models import Allocation, Hostel, Room
from housing.selectors.availability import hostel_balance, room_balances
from housing.serializers.hostel import HostelWrite
from housing.serializers.room import RoomWrite
from housing.services.allocations import refreshed_room, require_actor


def save_hostel(*, actor, values, instance_id=None):
    require_actor(actor, "inventory.write")
    serializer = HostelWrite(data=values, partial=instance_id is not None)
    serializer.is_valid(raise_exception=True)
    cleaned = serializer.validated_data

    try:
        with transaction.atomic():
            hostel = None
            if instance_id is not None:
                hostel = Hostel.objects.select_for_update().filter(pk=instance_id).first()
                if hostel is None:
                    raise NotFoundDomainError("Hostel not found.")
                if (
                    "code" in cleaned
                    and cleaned["code"].strip().upper() != hostel.code
                    and Allocation.objects.filter(room__hostel=hostel).exists()
                ):
                    raise IdentifierInUse()

            code = cleaned.get("code", hostel.code if hostel else "")
            name = cleaned.get("name", hostel.name if hostel else "")
            code = code.strip().upper()
            name = name.strip()
            if not code:
                raise ValidationDomainError("Enter a hostel code.", fields={"code": ["This field is required."]})
            if not name:
                raise ValidationDomainError("Enter a hostel name.", fields={"name": ["This field is required."]})

            duplicate = Hostel.objects.filter(code__iexact=code)
            if hostel is not None:
                duplicate = duplicate.exclude(pk=hostel.pk)
            if duplicate.exists():
                raise DuplicateCode("That hostel code is already in use.")

            if hostel is None:
                hostel = Hostel(code=code, name=name)
            else:
                hostel.code = code
                hostel.name = name
            hostel.save()
            rooms = list(room_balances().filter(hostel_id=hostel.pk))
            return hostel_balance(hostel, rooms)
    except IntegrityError as exc:
        error = translate_integrity_error(exc)
        if error is None:
            raise
        raise error from exc


def save_room(*, actor, values, instance_id=None):
    require_actor(actor, "inventory.write")
    serializer = RoomWrite(data=values, partial=instance_id is not None)
    serializer.is_valid(raise_exception=True)
    cleaned = serializer.validated_data

    try:
        with transaction.atomic():
            existing = None
            if instance_id is not None:
                existing = (
                    Room.objects.select_for_update().select_related("hostel")
                    .filter(pk=instance_id).first()
                )
                if existing is None:
                    raise NotFoundDomainError("Room not found.")

            hostel_id = cleaned.get("hostel_id", existing.hostel_id if existing else None)
            if hostel_id is None:
                raise ValidationDomainError(
                    "Select a hostel.", fields={"hostel_id": ["This field is required."]}
                )
            hostel = Hostel.objects.select_for_update().filter(pk=hostel_id).first()
            if hostel is None:
                raise NotFoundDomainError("Hostel not found.")

            number = cleaned.get("number", existing.number if existing else None)
            floor = cleaned.get("floor", existing.floor if existing else 0)
            capacity = cleaned.get("capacity", existing.capacity if existing else None)
            is_open = cleaned.get("is_open", existing.is_open if existing else True)

            if not number or not str(number).strip():
                raise ValidationDomainError(
                    "Enter a room number.", fields={"number": ["This field is required."]}
                )
            if capacity is None:
                raise ValidationDomainError(
                    "Enter a capacity.", fields={"capacity": ["This field is required."]}
                )
            number = str(number).strip()
            if capacity < 1:
                raise ValidationDomainError(
                    "Enter at least 1.", fields={"capacity": ["Enter at least 1."]}
                )
            if floor < 0:
                raise ValidationDomainError(
                    "Enter a nonnegative floor.", fields={"floor": ["Enter a nonnegative floor."]}
                )

            if existing is not None:
                history = Allocation.objects.filter(room=existing)
                if (hostel_id != existing.hostel_id or number != existing.number) and history.exists():
                    raise IdentifierInUse()
                occupied = Allocation.objects.filter(
                    room=existing, ended_at__isnull=True
                ).count()
                if not is_open and occupied:
                    raise RoomOccupied(
                        context={"room_id": existing.pk, "occupied": occupied}
                    )
                if capacity < occupied:
                    raise CapacityBelowOccupancy(
                        context={"room_id": existing.pk, "capacity": capacity, "occupied": occupied}
                    )

            duplicate = Room.objects.filter(hostel_id=hostel.pk, number__iexact=number)
            if existing is not None:
                duplicate = duplicate.exclude(pk=existing.pk)
            if duplicate.exists():
                raise DuplicateRoom("That room number already exists in this hostel.")

            if existing is None:
                room = Room.objects.create(
                    hostel=hostel, number=number, floor=floor, capacity=capacity, is_open=is_open
                )
            else:
                existing.hostel = hostel
                existing.number = number
                existing.floor = floor
                existing.capacity = capacity
                existing.is_open = is_open
                existing.save()
                room = existing
            return refreshed_room(room.pk)
    except IntegrityError as exc:
        error = translate_integrity_error(exc)
        if error is None:
            raise
        raise error from exc


def change_capacity(*, room_id, capacity, actor):
    return save_room(actor=actor, values={"capacity": capacity}, instance_id=room_id)


def close_room(*, room_id, actor):
    return save_room(actor=actor, values={"is_open": False}, instance_id=room_id)


def reopen_room(*, room_id, actor):
    return save_room(actor=actor, values={"is_open": True}, instance_id=room_id)


def _delete_record(actor, model, instance_id, in_use_check):
    require_actor(actor, "records.delete")
    with transaction.atomic():
        instance = model.objects.select_for_update().filter(pk=instance_id).first()
        if instance is None:
            raise NotFoundDomainError(f"{model.__name__} not found.")
        if in_use_check(instance):
            raise RecordInUse()
        try:
            instance.delete()
        except ProtectedError as exc:
            raise RecordInUse() from exc
    return None


def delete_hostel(*, actor, instance_id):
    return _delete_record(
        actor, Hostel, instance_id,
        lambda hostel: Room.objects.filter(hostel=hostel).exists()
        or Allocation.objects.filter(room__hostel=hostel).exists(),
    )


def delete_room(*, actor, instance_id):
    return _delete_record(
        actor, Room, instance_id,
        lambda room: Allocation.objects.filter(room=room).exists(),
    )
