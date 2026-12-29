import time

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, Throttled, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.core.cache import cache

from housing.permissions import access_for
from housing.serializers.session import identity

LOGIN_FAILURE_LIMIT = 5
LOGIN_LOCK_SECONDS = 300


def _throttle_key(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
    ip = forwarded or request.META.get("REMOTE_ADDR", "unknown")
    return f"login-fail:{ip}"


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    return Response({"csrfToken": get_token(request)})


@api_view(["POST"])
@permission_classes([AllowAny])
def sign_in(request):
    key = _throttle_key(request)
    record = cache.get(key) or {"count": 0, "until": 0.0}
    now = time.time()
    if record["count"] >= LOGIN_FAILURE_LIMIT and record["until"] > now:
        raise Throttled(wait=max(1, int(record["until"] - now)))
    if record["until"] <= now:
        record = {"count": 0, "until": 0.0}

    data = request.data if isinstance(request.data, dict) else {}
    unexpected = set(data.keys()) - {"username", "password"}
    if unexpected:
        raise ValidationError({field: ["Unexpected field."] for field in sorted(unexpected)})
    username = str(data.get("username") or "").strip()
    password = data.get("password")
    if not username or not isinstance(password, str) or not password:
        cache.set(
            key,
            {"count": record["count"] + 1, "until": now + LOGIN_LOCK_SECONDS},
            timeout=LOGIN_LOCK_SECONDS,
        )
        return Response(
            {"code": "invalid_credentials", "detail": "Enter a username and password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user = authenticate(request, username=username, password=password)
    if user is None or not user.is_active:
        cache.set(
            key,
            {"count": record["count"] + 1, "until": now + LOGIN_LOCK_SECONDS},
            timeout=LOGIN_LOCK_SECONDS,
        )
        return Response(
            {"code": "invalid_credentials", "detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    cache.delete(key)
    login(request, user)
    return Response({**identity(request.user), "csrfToken": get_token(request)})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(identity(request.user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def sign_out(request):
    logout(request)
    return Response({})


csrf.csrf_exempt = False
sign_in.csrf_exempt = False
sign_out.csrf_exempt = False

__all__ = ["identity", "csrf", "sign_in", "me", "sign_out"]
