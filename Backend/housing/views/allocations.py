from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from housing.exceptions import NotFoundDomainError
from housing.models import Allocation
from housing.pagination import ListPages
from housing.permissions import HasHousingPermission
from housing.selectors.directory import stays
from housing.serializers.allocation import (
    AllocationQuery,
    AssignBody,
    CheckoutBody,
    TransferBody,
)
from housing.services.allocations import assign, check_out, stay, transfer
from housing.views.common import parse_pk, selector_scope


class AllocationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        permission = "housing.read" if self.action in {"list", "retrieve"} else "allocations.write"
        return [HasHousingPermission(permission)]

    def list(self, request):
        params = AllocationQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        scope = selector_scope(
            params.validated_data,
            ("status", "student_id", "hostel_id", "room_id", "q"),
        )
        queryset = stays(**scope)
        pager = ListPages()
        page = pager.paginate_queryset(queryset, request)
        return pager.get_paginated_response([stay(item) for item in page])

    def retrieve(self, request, pk=None):
        item = (
            Allocation.objects.select_related("student", "room__hostel")
            .filter(pk=parse_pk(pk))
            .first()
        )
        if item is None:
            raise NotFoundDomainError("Allocation not found.")
        return Response(stay(item))

    def create(self, request):
        body = AssignBody(data=request.data)
        body.is_valid(raise_exception=True)
        payload = assign(
            student_id=body.validated_data["student_id"],
            room_id=body.validated_data["room_id"],
            actor=request.user,
        )
        return Response(payload, status=201)

    @action(detail=True, methods=["post"])
    def transfer(self, request, pk=None):
        body = TransferBody(data=request.data)
        body.is_valid(raise_exception=True)
        payload = transfer(
            allocation_id=parse_pk(pk),
            room_id=body.validated_data["room_id"],
            actor=request.user,
        )
        return Response(payload)

    @action(detail=True, methods=["post"])
    def checkout(self, request, pk=None):
        body = CheckoutBody(data=request.data if isinstance(request.data, dict) else {})
        body.is_valid(raise_exception=True)
        payload = check_out(allocation_id=parse_pk(pk), actor=request.user)
        return Response(payload)
