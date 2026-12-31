from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError
from housing.models import Hostel, Room, Allocation
from housing.permissions import require_permission
from housing.exceptions import Problem, get_or_404, conflict
from housing.selectors.availability import balance, room_balances


@transaction.atomic
def change_capacity(*, room_id, actor, capacity=None, is_open=None):
    require_permission(actor, "inventory.write")
    room = get_or_404(Room.objects.select_for_update(), pk=room_id)
    size = room.capacity if capacity is None else capacity
    opened = room.is_open if is_open is None else is_open
    if type(size) is not int or size < 1:
        raise ValidationError({"capacity": ["Enter at least 1."]})
    if type(opened) is not bool:
        raise ValidationError({"is_open": ["Use true or false."]})
    n = Allocation.objects.filter(room_id=room.pk, ended_at__isnull=True).count()
    if n and not opened:
        raise conflict("room_occupied")
    if size < n:
        raise conflict("capacity_below_occupancy", occupied=n)
    room.capacity, room.is_open = size, opened
    room.save(update_fields=["capacity", "is_open"])
    return balance(room_balances().get(pk=room.pk))


def _is_unique_hostel_code_error(error):
    diag = getattr(error.__cause__, "diag", None)
    if getattr(diag, "constraint_name", None) == "unique_hostel_code":
        return True
    message = str(error)
    return "unique_hostel_code" in message or (
        "UNIQUE constraint failed" in message and "housing_hostel" in message
    )


@transaction.atomic
def save_hostel(*, actor, values, instance_id=None):
    require_permission(actor, "inventory.write")
    if not isinstance(values, dict):
        raise ValidationError({"body": ["Send a JSON object."]})

    hostel = None
    if instance_id is not None:
        hostel = get_or_404(Hostel.objects.select_for_update(), pk=instance_id)

    raw_code = values["code"] if "code" in values else (hostel.code if hostel is not None else None)
    raw_name = values["name"] if "name" in values else (hostel.name if hostel is not None else None)

    errors = {}
    if not isinstance(raw_code, str):
        errors["code"] = ["Enter a hostel code."]
        code = ""
    else:
        code = raw_code.strip().upper()
        if not code:
            errors["code"] = ["Enter a hostel code."]
        elif len(code) > 12:
            errors["code"] = ["Use at most 12 characters."]

    if not isinstance(raw_name, str):
        errors["name"] = ["Enter a hostel name."]
        name = ""
    else:
        name = raw_name.strip()
        if not name:
            errors["name"] = ["Enter a hostel name."]
        elif len(name) > 100:
            errors["name"] = ["Use at most 100 characters."]

    if errors:
        raise ValidationError(errors)

    duplicates = Hostel.objects.filter(code__iexact=code)
    if hostel is not None:
        duplicates = duplicates.exclude(pk=hostel.pk)
    if duplicates.exists():
        raise Problem(
            "duplicate_code",
            "A hostel with this code already exists.",
            status=409,
            context={"code": code},
        )

    if hostel is not None and code != hostel.code:
        # Lock affected rooms in ascending ID order before checking stay history.
        list(Room.objects.select_for_update().filter(hostel_id=hostel.pk).order_by("pk"))
        if Allocation.objects.filter(room__hostel_id=hostel.pk).exists():
            raise Problem(
                "identifier_in_use",
                "This hostel code cannot be changed after a stay has been recorded.",
                status=409,
                context={"hostel_id": hostel.pk, "code": hostel.code},
            )

    try:
        with transaction.atomic():
            if hostel is None:
                return Hostel.objects.create(code=code, name=name)
            hostel.code = code
            hostel.name = name
            hostel.save(update_fields=["code", "name"])
            return hostel
    except IntegrityError as error:
        if _is_unique_hostel_code_error(error):
            raise Problem(
                "duplicate_code",
                "A hostel with this code already exists.",
                status=409,
                context={"code": code},
            ) from error
        raise


@transaction.atomic
def delete_hostel(*, actor, instance_id):
    require_permission(actor, "records.delete")
    hostel = get_or_404(Hostel.objects.select_for_update(), pk=instance_id)
    if Room.objects.filter(hostel_id=hostel.pk).exists():
        raise Problem(
            "record_in_use",
            "This hostel still has rooms and cannot be deleted.",
            status=409,
            context={"hostel_id": hostel.pk},
        )
    try:
        hostel.delete()
    except ProtectedError as error:
        raise Problem(
            "record_in_use",
            "This hostel still has rooms and cannot be deleted.",
            status=409,
            context={"hostel_id": hostel.pk},
        ) from error
