from rest_framework import mixins, viewsets
from rest_framework.response import Response

from housing.exceptions import NotFoundDomainError
from housing.models import Student
from housing.pagination import ListPages
from housing.permissions import HasHousingPermission
from housing.selectors.directory import students as read_students
from housing.serializers.student import StudentQuery, student_detail
from housing.services.students import delete_student, save_student
from housing.views.common import parse_pk, selector_scope


class StudentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            permission = "housing.read"
        elif self.action == "destroy":
            permission = "records.delete"
        else:
            permission = "students.write"
        return [HasHousingPermission(permission)]

    def list(self, request):
        params = StudentQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        scope = selector_scope(params.validated_data, ("q", "is_active", "assigned"))
        queryset = read_students(**scope)
        pager = ListPages()
        page = pager.paginate_queryset(queryset, request)
        return pager.get_paginated_response([student_detail(student) for student in page])

    def retrieve(self, request, pk=None):
        student = (
            Student.objects.prefetch_related("allocations__room__hostel")
            .filter(pk=parse_pk(pk))
            .first()
        )
        if student is None:
            raise NotFoundDomainError("Student not found.")
        return Response(student_detail(student))

    def create(self, request):
        return Response(save_student(actor=request.user, values=request.data), status=201)

    def partial_update(self, request, pk=None):
        return Response(
            save_student(actor=request.user, values=request.data, instance_id=parse_pk(pk))
        )

    def destroy(self, request, pk=None):
        delete_student(actor=request.user, instance_id=parse_pk(pk))
        return Response(status=204)
