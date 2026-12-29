from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from housing.permissions import HasHousingPermission
from housing.selectors.overview import overview as read_overview


@api_view(["GET"])
@permission_classes([HasHousingPermission.for_permission("housing.read")])
def overview(request):
    return Response(read_overview())
