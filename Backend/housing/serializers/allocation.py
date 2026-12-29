from rest_framework import serializers

from .query import AllocationQuery, StrictSerializer


class AssignBody(StrictSerializer):
    student_id = serializers.IntegerField(min_value=1)
    room_id = serializers.IntegerField(min_value=1)


class TransferBody(StrictSerializer):
    room_id = serializers.IntegerField(min_value=1)


class CheckoutBody(StrictSerializer):
    pass


__all__ = ["AllocationQuery", "AssignBody", "TransferBody", "CheckoutBody"]
