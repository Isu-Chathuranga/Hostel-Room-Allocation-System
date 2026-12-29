from rest_framework import serializers
from housing.selectors.availability import summarize

class HostelInput(serializers.Serializer):
    code = serializers.CharField(max_length=12)
    name = serializers.CharField(max_length=100)

    def validate_code(self, value):
        value = value.upper()
        if len(value) > 12:
            raise serializers.ValidationError("Use at most 12 characters.")
        return value

class HostelQuery(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, default="", max_length=100)

def hostel_row(hostel, rooms):
    rows = list(rooms)
    return {"id": hostel.pk, "name": hostel.name, "code": hostel.code,
            "floors": sorted({r.floor for r in rows}), **summarize(rows)}