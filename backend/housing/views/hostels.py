from collections import defaultdict

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from housing.models import Hostel, Room
from housing.pagination import Pagination  # CHECK: Sarujan ge paginator
from housing.permissions import require  # CHECK
from housing.selectors.availability import with_occupancy  # CHECK: rooms annotate karana function
from housing.serializers.hostel import HostelQuery, hostel_row

READ = "housing.read"


def hostel_rows(hostels):
    """Hostel kiyak thibunath rooms query EKAI."""
    groups = defaultdict(list)
    ids = [h.pk for h in hostels]
    for room in with_occupancy(Room.objects.filter(hostel_id__in=ids)):
        groups[room.hostel_id].append(room)
    return [hostel_row(h, groups[h.pk]) for h in hostels]


class HostelViewSet(viewsets.ViewSet):
    def list(self, request):
        require(request.user, READ)
        query = HostelQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        q = query.validated_data["q"].strip()

        hostels = Hostel.objects.order_by("code", "pk")
        if q:
            hostels = hostels.filter(Q(code__icontains=q) | Q(name__icontains=q))

        paginator = Pagination()
        page = paginator.paginate_queryset(hostels, request, view=self)
        return paginator.get_paginated_response(hostel_rows(page))

    def retrieve(self, request, pk=None):
        require(request.user, READ)
        hostel = get_object_or_404(Hostel, pk=pk)
        return Response(hostel_rows([hostel])[0])