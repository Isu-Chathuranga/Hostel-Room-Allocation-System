from django.db import IntegrityError
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class DomainError(Exception):
    status_code = status.HTTP_409_CONFLICT
    code = "conflict"

    def __init__(self, detail=None, *, code=None, status_code=None, fields=None, context=None):
        self.detail = detail or self.__class__.__name__
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.fields = fields
        self.context = context
        super().__init__(self.detail)

    def to_dict(self):
        payload = {"code": self.code, "detail": self.detail}
        if self.fields is not None:
            payload["fields"] = self.fields
        if self.context is not None:
            payload["context"] = self.context
        return payload


class ValidationDomainError(DomainError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "validation_error"


class NotFoundDomainError(DomainError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class RoomFull(DomainError):
    code = "room_full"
    default_detail = "No beds remain. Choose another room."

    def __init__(self, context=None):
        super().__init__(self.default_detail, context=context)


class RoomClosed(DomainError):
    code = "room_closed"
    default_detail = "This room is closed for maintenance."

    def __init__(self, context=None):
        super().__init__(self.default_detail, context=context)


class StudentAlreadyAllocated(DomainError):
    code = "student_already_allocated"
    default_detail = "This student already has an active allocation."

    def __init__(self, context=None):
        super().__init__(self.default_detail, context=context)


class StudentInactive(DomainError):
    code = "student_inactive"
    default_detail = "Inactive students cannot be assigned a room."


class AllocationEnded(DomainError):
    code = "allocation_ended"
    default_detail = "This stay has already ended. Refresh and select the active stay."


class SameRoom(DomainError):
    code = "same_room"
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The student is already in that room."


class DuplicateCode(DomainError):
    code = "duplicate_code"
    default_detail = "That code is already in use."


class DuplicateRoom(DomainError):
    code = "duplicate_room"
    default_detail = "That room number already exists in this hostel."


class CapacityBelowOccupancy(DomainError):
    code = "capacity_below_occupancy"
    default_detail = "Capacity cannot be lower than the number of current residents."


class RoomOccupied(DomainError):
    code = "room_occupied"
    default_detail = "Check out or transfer residents before closing this room."


class StudentHoused(DomainError):
    code = "student_housed"
    default_detail = "Check out this student before deactivating them."


class IdentifierInUse(DomainError):
    code = "identifier_in_use"
    default_detail = "This identifier is retained in allocation history and cannot be changed."


class RecordInUse(DomainError):
    code = "record_in_use"
    default_detail = "This record is referenced by other records and cannot be deleted."


class DataIntegrityIssue(DomainError):
    code = "integrity_error"
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Stored occupancy data is inconsistent and requires investigation."


CONSTRAINT_ERRORS = {
    "one_open_stay_per_student": lambda: StudentAlreadyAllocated(),
    "valid_stay_end": lambda: ValidationDomainError("Check the stay dates and end fields."),
    "hostel_code_unique": lambda: DuplicateCode("That hostel code is already in use."),
    "hostel_code_nonblank": lambda: ValidationDomainError("Enter a hostel code.", fields={"code": ["This field may not be blank."]}),
    "hostel_name_nonblank": lambda: ValidationDomainError("Enter a hostel name.", fields={"name": ["This field may not be blank."]}),
    "room_number_per_hostel": lambda: DuplicateRoom(),
    "room_number_nonblank": lambda: ValidationDomainError("Enter a room number.", fields={"number": ["This field may not be blank."]}),
    "room_capacity_positive": lambda: ValidationDomainError("Enter at least 1.", fields={"capacity": ["Enter at least 1."]}),
    "student_no_unique": lambda: DuplicateCode("That student number is already in use."),
    "student_no_nonblank": lambda: ValidationDomainError("Enter a student number.", fields={"student_no": ["This field may not be blank."]}),
    "student_name_nonblank": lambda: ValidationDomainError("Enter a full name.", fields={"full_name": ["This field may not be blank."]}),
}


def translate_integrity_error(exc):
    message = str(exc)
    for name, factory in CONSTRAINT_ERRORS.items():
        if name in message:
            return factory()
    return None


def exception_handler(exc, context):
    if isinstance(exc, DomainError):
        return Response(exc.to_dict(), status=exc.status_code)

    if isinstance(exc, NotAuthenticated):
        return Response(
            {"code": "not_authenticated", "detail": "Authentication credentials were not provided."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if isinstance(exc, ProtectedError):
        error = RecordInUse()
        return Response(error.to_dict(), status=error.status_code)

    if isinstance(exc, IntegrityError):
        error = translate_integrity_error(exc)
        if error is not None:
            return Response(error.to_dict(), status=error.status_code)
        raise exc

    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    status_code = response.status_code
    if isinstance(data, dict) and "detail" in data:
        detail = str(data["detail"])
        if status_code == status.HTTP_401_UNAUTHORIZED:
            code = "not_authenticated"
        elif "CSRF" in detail or "csrf" in detail:
            code = "csrf_failed"
        elif status_code == status.HTTP_403_FORBIDDEN:
            code = "permission_denied"
        elif status_code == status.HTTP_404_NOT_FOUND:
            code = "not_found"
        elif status_code == status.HTTP_405_METHOD_NOT_ALLOWED:
            code = "method_not_allowed"
        else:
            code = "request_failed"
        response.data = {"code": code, "detail": detail}
    else:
        fields = data if isinstance(data, dict) else {"non_field_errors": data}
        response.data = {
            "code": "validation_error",
            "detail": "Check the form.",
            "fields": fields,
        }
    return response
