from rest_framework import serializers

from housing.permissions import access_for


def identity(user):
    return {
        "id": user.pk,
        "username": user.get_username(),
        "display_name": user.get_full_name().strip() or user.get_username(),
        **access_for(user),
    }


class LoginInput(serializers.Serializer):
    username = serializers.CharField(allow_blank=False, trim_whitespace=True)
    password = serializers.CharField(write_only=True, allow_blank=False, trim_whitespace=False)

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError({"body": ["Send a JSON object."]})
        unexpected = set(data) - set(self.fields)
        if unexpected:
            raise serializers.ValidationError(
                {field: ["Unexpected field."] for field in sorted(unexpected)}
            )
        return super().to_internal_value(data)

    def validate(self, attrs):
        username = attrs.get("username")
        password = attrs.get("password")
        errors = {}
        if not isinstance(username, str) or not username.strip():
            errors["username"] = ["This field is required."]
        if not isinstance(password, str) or not password:
            errors["password"] = ["This field is required."]
        if errors:
            raise serializers.ValidationError(errors)
        return {"username": username, "password": password}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop("password", None)
        return data
