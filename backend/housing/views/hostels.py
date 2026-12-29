from collections import defaultdict
from django.db.models import Q
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from housing.exceptions import get_or_404
from housing.models import Hostel
from housing.pagination import ListPages
from housing.permissions import HasHousingPermission
from housing.selectors.availability import room_balances
from housing.serializers.hostel import HostelQuery, hostel_row

def rows_for(hostels):
    groups = defaultdict(list)
    for room in room_balances().filter(hostel_id__in=[h.pk for h in hostels]):
        groups[room.hostel_id].append(room)
    return [hostel_row(h, groups[h.pk]) for h in hostels]

class HostelViewSet(ViewSet):
    permission_classes = [HasHousingPermission]
    required_permissions = {"list": "housing.read", "retrieve": "housing.read"}

    def list(self, request):
        query = HostelQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        q = query.validated_data["q"]
        hostels = Hostel.objects.order_by("code", "pk")
        if q:
            hostels = hostels.filter(Q(code__icontains=q) | Q(name__icontains=q))
        pages = ListPages()
        page = pages.paginate_queryset(hostels, request, view=self)
        return pages.get_paginated_response(rows_for(page))

    def retrieve(self, request, pk=None):
        hostel = get_or_404(Hostel, pk=pk)
        return Response(rows_for([hostel])[0])