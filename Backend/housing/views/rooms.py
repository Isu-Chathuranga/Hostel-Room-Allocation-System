from rest_framework import mixins, viewsets
from rest_framework.response import Response

from housing.exceptions import NotFoundDomainError
from housing.models import Allocation
from housing.pagination import ListPages, ResidentPages
from housing.permissions import HasHousingPermission
from housing.selectors.availability import balance, room_balances
from housing.selectors.board import board as read_board
from housing.serializers.room import ResidentQuery, RoomQuery
from housing.services.inventory import delete_room, save_room
from housing.views.common import parse_pk, selector_scope


def resident_row(allocation):
    started = allocation.started_at.isoformat() if allocation.started_at else None
    return {
        "allocation_id": allocation.pk,
        "student_id": allocation.student_id,
        "id": allocation.student_id,
        "student_no": allocation.student.student_no,
        "full_name": allocation.student.full_name,
        "started_at": started,
        "start_date": started,
    }


class RoomViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            permission = "housing.read"
        elif self.action == "destroy":
            permission = "records.delete"
        else:
            permission = "inventory.write"
        return [HasHousingPermission(permission)]

    def list(self, request):
        params = RoomQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        scope = selector_scope(
            params.validated_data, ("hostel_id", "floor", "status", "q")
        )
        meta, matches = read_board(**scope)
        pager = ListPages()
        page = pager.paginate_queryset(matches, request)
        return Response({**pager.get_paginated_response(page).data, **meta})

    def retrieve(self, request, pk=None):
        room_id = parse_pk(pk)
        room = room_balances().filter(pk=room_id).first()
        if room is None:
            raise NotFoundDomainError("Room not found.")
        if request.query_params:
            params = ResidentQuery(data=request.query_params)
            params.is_valid(raise_exception=True)
        else:
            params = ResidentQuery(data={})
            params.is_valid(raise_exception=True)

        active = (
            Allocation.objects.filter(room_id=room_id, ended_at__isnull=True)
            .select_related("student")
            .order_by("student__student_no", "student__pk")
        )
        residents = [resident_row(item) for item in active]
        pager = ResidentPages()
        page = pager.paginate_queryset(residents, request)
        residents_page = pager.get_paginated_response(page).data
        return Response({
            **balance(room),
            "residents_page": residents_page,
            "residents": residents_page["results"],
        })

    def create(self, request):
        return Response(save_room(actor=request.user, values=request.data), status=201)

    def partial_update(self, request, pk=None):
        return Response(
            save_room(actor=request.user, values=request.data, instance_id=parse_pk(pk))
        )

    def destroy(self, request, pk=None):
        delete_room(actor=request.user, instance_id=parse_pk(pk))
        return Response(status=204)
