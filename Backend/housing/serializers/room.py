from rest_framework import serializers

from .query import ResidentQuery, RoomQuery, StrictSerializer


class RoomWrite(StrictSerializer):
    hostel_id = serializers.IntegerField(min_value=1, required=False)
    number = serializers.CharField(max_length=12, trim_whitespace=True, required=False)
    floor = serializers.IntegerField(min_value=0, required=False)
    capacity = serializers.IntegerField(min_value=1, required=False)
    is_open = serializers.BooleanField(required=False)


__all__ = ["RoomQuery", "ResidentQuery", "RoomWrite"]
