from rest_framework import serializers

from .query import HostelQuery, StrictSerializer


class HostelWrite(StrictSerializer):
    code = serializers.CharField(max_length=12, trim_whitespace=True)
    name = serializers.CharField(max_length=100, trim_whitespace=True)


__all__ = ["HostelQuery", "HostelWrite"]
