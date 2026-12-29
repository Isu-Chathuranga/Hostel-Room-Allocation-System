from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from housing.views import auth, overview
from housing.views.allocations import AllocationViewSet
from housing.views.hostels import HostelViewSet
from housing.views.rooms import RoomViewSet
from housing.views.students import StudentViewSet

router = DefaultRouter()
router.register("hostels", HostelViewSet, basename="hostel")
router.register("rooms", RoomViewSet, basename="room")
router.register("students", StudentViewSet, basename="student")
router.register("allocations", AllocationViewSet, basename="allocation")


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error"}, status=503)
    return Response({"status": "ok"})


urlpatterns = [
    path("health/", health, name="health"),
    path("auth/csrf/", auth.csrf, name="csrf"),
    path("auth/login/", auth.sign_in, name="login"),
    path("auth/me/", auth.me, name="me"),
    path("auth/logout/", auth.sign_out, name="logout"),
    path("overview/", overview.overview, name="overview"),
    path("", include(router.urls)),
]
