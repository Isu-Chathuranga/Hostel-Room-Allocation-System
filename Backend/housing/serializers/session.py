from housing.permissions import access_for


def identity(user):
    return {
        "id": user.pk,
        "username": user.get_username(),
        "display_name": user.get_full_name().strip() or user.get_username(),
        **access_for(user),
    }
