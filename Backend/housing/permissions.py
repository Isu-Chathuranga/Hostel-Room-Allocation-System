from rest_framework.permissions import BasePermission

ADMIN_GROUP = "Administrators"
WARDEN_GROUP = "Wardens"

WARDEN_PERMISSIONS = ["housing.read", "students.write", "allocations.write"]
ADMIN_PERMISSIONS = [*WARDEN_PERMISSIONS, "inventory.write", "records.delete"]


def access_for(user):
    if not user or not getattr(user, "is_active", False):
        return {"role": None, "permissions": []}
    if getattr(user, "is_superuser", False):
        return {"role": "Administrator", "permissions": list(ADMIN_PERMISSIONS)}
    groups = set(user.groups.values_list("name", flat=True))
    recognized = groups & {ADMIN_GROUP, WARDEN_GROUP}
    if len(recognized) != 1:
        return {"role": None, "permissions": []}
    role = recognized.pop()
    if role == ADMIN_GROUP:
        if not getattr(user, "is_staff", False):
            return {"role": None, "permissions": []}
        return {"role": "Administrator", "permissions": list(ADMIN_PERMISSIONS)}
    return {"role": "Warden", "permissions": list(WARDEN_PERMISSIONS)}


def allows(user, key):
    return key in access_for(user)["permissions"]


class HasHousingPermission(BasePermission):
    permission = None

    def __init__(self, permission=None):
        if permission is not None:
            self.permission = permission

    def __call__(self, *args, **kwargs):
        return self

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return self.permission is not None and allows(user, self.permission)

    @classmethod
    def for_permission(cls, permission):
        return type(
            f"HasHousingPermission_{permission}",
            (cls,),
            {"permission": permission},
        )
