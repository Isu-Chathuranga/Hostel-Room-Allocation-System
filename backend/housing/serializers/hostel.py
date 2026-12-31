from rest_framework import serializers

from housing.models import Hostel
from housing.selectors.availability import summarize


def _max(name):
    return Hostel._meta.get_field(name).max_length


class HostelInput(serializers.Serializer):
    code = serializers.CharField(max_length=_max("code"))
    name = serializers.CharField(max_length=_max("name"))


class HostelQuery(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, default="", max_length=100)
    page = serializers.IntegerField(required=False, min_value=1, default=1)


def hostel_row(hostel, rooms):
    rows = list(rooms)
    return {
        "id": hostel.pk,
        "name": hostel.name,
        "code": hostel.code,
        "floors": sorted({r.floor for r in rows}),
        **summarize(rows),  # summary + status_counts
    }