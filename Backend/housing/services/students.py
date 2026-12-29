from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from housing.exceptions import (
    DuplicateCode,
    IdentifierInUse,
    NotFoundDomainError,
    RecordInUse,
    StudentHoused,
    ValidationDomainError,
    translate_integrity_error,
)
from housing.models import Allocation, Student
from housing.serializers.student import StudentWrite, student_detail
from housing.services.allocations import require_actor


def save_student(*, actor, values, instance_id=None):
    require_actor(actor, "students.write")
    serializer = StudentWrite(data=values, partial=instance_id is not None)
    serializer.is_valid(raise_exception=True)
    cleaned = serializer.validated_data

    try:
        with transaction.atomic():
            student = None
            if instance_id is not None:
                student = Student.objects.select_for_update().filter(pk=instance_id).first()
                if student is None:
                    raise NotFoundDomainError("Student not found.")

            number = cleaned.get("student_no", student.student_no if student else "")
            full_name = cleaned.get("full_name", student.full_name if student else "")
            is_active = cleaned.get("is_active", student.is_active if student else True)
            number = number.strip().upper()
            full_name = full_name.strip()
            if not number:
                raise ValidationDomainError(
                    "Enter a student number.", fields={"student_no": ["This field is required."]}
                )
            if not full_name:
                raise ValidationDomainError(
                    "Enter a full name.", fields={"full_name": ["This field is required."]}
                )

            if student is not None and number != student.student_no:
                if Allocation.objects.filter(student=student).exists():
                    raise IdentifierInUse()

            duplicate = Student.objects.filter(student_no__iexact=number)
            if student is not None:
                duplicate = duplicate.exclude(pk=student.pk)
            if duplicate.exists():
                raise DuplicateCode("That student number is already in use.")

            if student is not None and not is_active:
                if Allocation.objects.filter(student=student, ended_at__isnull=True).exists():
                    raise StudentHoused()

            if student is None:
                student = Student(student_no=number, full_name=full_name, is_active=is_active)
            else:
                student.student_no = number
                student.full_name = full_name
                student.is_active = is_active
            student.save()
            return student_detail(student)
    except IntegrityError as exc:
        error = translate_integrity_error(exc)
        if error is None:
            raise
        raise error from exc


def deactivate_student(*, student_id, actor):
    return save_student(actor=actor, values={"is_active": False}, instance_id=student_id)


def delete_student(*, actor, instance_id):
    require_actor(actor, "records.delete")
    with transaction.atomic():
        student = Student.objects.select_for_update().filter(pk=instance_id).first()
        if student is None:
            raise NotFoundDomainError("Student not found.")
        if Allocation.objects.filter(student=student).exists():
            raise RecordInUse()
        try:
            student.delete()
        except ProtectedError as exc:
            raise RecordInUse() from exc
    return None
