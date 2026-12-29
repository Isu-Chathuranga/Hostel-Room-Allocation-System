from rest_framework import serializers


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        unexpected = set(data.keys()) - set(self.fields.keys())
        if unexpected:
            raise serializers.ValidationError(
                {key: ["Unexpected field."] for key in sorted(unexpected)}
            )
        return super().to_internal_value(data)


class StrictBooleanField(serializers.BooleanField):
    def get_value(self, dictionary):
        return dictionary.get(self.field_name, serializers.empty)

    def to_internal_value(self, data):
        if isinstance(data, bool):
            return data
        if isinstance(data, str) and data.strip().lower() in {"true", "false"}:
            return data.strip().lower() == "true"
        self.fail("invalid", input=data)


class PageFieldsMixin(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)


class HostelQuery(PageFieldsMixin, StrictSerializer):
    q = serializers.CharField(required=False, allow_blank=True, default="")


class RoomQuery(PageFieldsMixin, StrictSerializer):
    hostel_id = serializers.IntegerField(min_value=1, required=False)
    floor = serializers.IntegerField(min_value=0, required=False)
    status = serializers.ChoiceField(
        choices=["available", "full", "maintenance"], required=False
    )
    q = serializers.CharField(required=False, allow_blank=True, default="")


class ResidentQuery(StrictSerializer):
    residents_page = serializers.IntegerField(min_value=1, default=1)


class StudentQuery(PageFieldsMixin, StrictSerializer):
    q = serializers.CharField(required=False, allow_blank=True, default="")
    is_active = StrictBooleanField(required=False)
    assigned = StrictBooleanField(required=False)


class AllocationQuery(PageFieldsMixin, StrictSerializer):
    status = serializers.ChoiceField(
        choices=["active", "ended", "all"], default="active"
    )
    student_id = serializers.IntegerField(min_value=1, required=False)
    hostel_id = serializers.IntegerField(min_value=1, required=False)
    room_id = serializers.IntegerField(min_value=1, required=False)
    q = serializers.CharField(required=False, allow_blank=True, default="")
