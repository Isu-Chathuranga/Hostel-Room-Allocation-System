from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

ADMIN_GROUP = "Administrators"
WARDEN_GROUP = "Wardens"

READ_WRITE = ("housing.read", "students.write", "allocations.write")
ADMIN = READ_WRITE + ("inventory.write", "records.delete")

WARDEN_PERMISSIONS = list(READ_WRITE)
ADMIN_PERMISSIONS = list(ADMIN)


def access_for(user):
    none = {"role": None, "permissions": []}
    if not user or not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return none
    if getattr(user, "is_superuser", False):
        return {"role": "Administrator", "permissions": list(ADMIN)}
    groups = set(user.groups.values_list("name", flat=True))
    recognized = groups & {ADMIN_GROUP, WARDEN_GROUP}
    if len(recognized) != 1:
        return none
    role = recognized.pop()
    if role == ADMIN_GROUP:
        if not getattr(user, "is_staff", False):
            return none
        return {"role": "Administrator", "permissions": list(ADMIN)}
    return {"role": "Warden", "permissions": list(READ_WRITE)}


def allows(actor, key):
    return bool(key) and key in access_for(actor)["permissions"]


def require_permission(actor, key):
    if not allows(actor, key):
        raise PermissionDenied("You do not have permission for this action.")


class HasHousingPermission(BasePermission):
    permission = None

    def __init__(self, permission=None):
        if permission is not None:
            self.permission = permission

    def __call__(self, *args, **kwargs):
        return self

    def has_permission(self, request, view):
        key = self.permission
        if key is None:
            mapping = getattr(view, "required_permissions", None)
            if isinstance(mapping, dict):
                key = mapping.get(getattr(view, "action", None))
        return allows(getattr(request, "user", None), key)

    @classmethod
    def for_permission(cls, permission):
        return type(
            f"HasHousingPermission_{permission}",
            (cls,),
            {"permission": permission},
        )
