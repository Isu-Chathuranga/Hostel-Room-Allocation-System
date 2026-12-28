from rest_framework import serializers
from housing.selectors.availability import summarize

class HostelInput(serializers.Serializer):
    code=serializers.charfield(max_length=12)
    name=serializers.charfield(max_length=100)

    def validate(self, value):#define
        value=value.upper
        if len(value)>12:
            raise serializers.ValidationError("Code must be less than or equal to 12 characters.")
        return value
    class HostelQuery(serializers.Serializer):
        q=serializers.CharField(required=False, allow_blank=True, max_length=100)

    def hostel_row(hostel,rooms):
        rows=list(rooms)#convert to the list
        return {
            "id":hostel.pk,
            "code":hostel.code,
            "name":hostel.name,
            "floors":sorted({r.floor for r in rows}),
            **summarize(rows)
            }
        