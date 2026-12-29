from collections import defaultdict

from django.db.models import Q
from rest_framework import mixins, viewsets
from rest_framework.response import Response

from housing.models import Hostel
from housing.pagination import ListPages
from housing.permissions import HasHousingPermission
from housing.selectors.availability import hostel_balance, room_balances
from housing.serializers.hostel import HostelQuery
from housing.services.inventory import delete_hostel, save_hostel
from housing.views.common import parse_pk


class HostelViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            permission = "housing.read"
        elif self.action == "destroy":
            permission = "records.delete"
        else:
            permission = "inventory.write"
        return [HasHousingPermission(permission)]

    @staticmethod
    def hostel_rows(q=""):
        groups = defaultdict(list)
        for room in room_balances():
            groups[room.hostel_id].append(room)
        qs = Hostel.objects.order_by("code", "pk")
        needle = q.strip()
        if needle:
            qs = qs.filter(Q(name__icontains=needle) | Q(code__icontains=needle))
        return [hostel_balance(hostel, groups[hostel.pk]) for hostel in qs]

    def list(self, request):
        params = HostelQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        rows = self.hostel_rows(params.validated_data["q"])
        pager = ListPages()
        page = pager.paginate_queryset(rows, request)
        return pager.get_paginated_response(page)

    def retrieve(self, request, pk=None):
        hostel_id = parse_pk(pk)
        groups = defaultdict(list)
        for room in room_balances().filter(hostel_id=hostel_id):
            groups[room.hostel_id].append(room)
        hostel = Hostel.objects.filter(pk=hostel_id).first()
        if hostel is None:
            from housing.exceptions import NotFoundDomainError
            raise NotFoundDomainError("Hostel not found.")
        return Response(hostel_balance(hostel, groups[hostel.pk]))

    def create(self, request):
        return Response(save_hostel(actor=request.user, values=request.data), status=201)

    def partial_update(self, request, pk=None):
        return Response(
            save_hostel(actor=request.user, values=request.data, instance_id=parse_pk(pk))
        )

    def destroy(self, request, pk=None):
        delete_hostel(actor=request.user, instance_id=parse_pk(pk))
        return Response(status=204)
