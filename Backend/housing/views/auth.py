import time

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.middleware.csrf import get_token, rotate_token
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import Throttled
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from housing.serializers.session import LoginInput, identity


def _throttle_config():
    config = getattr(settings, "LOGIN_THROTTLE", {})
    return config.get("FAILURE_LIMIT", 5), config.get("LOCK_SECONDS", 300)


def _throttle_key(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
    ip = forwarded or request.META.get("REMOTE_ADDR", "unknown")
    return f"login-fail:{ip}"


def _record_failure(key, count, until, lock_seconds):
    cache.set(key, {"count": count, "until": until}, timeout=lock_seconds)


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    return Response({"csrfToken": get_token(request)})


@api_view(["POST"])
@permission_classes([AllowAny])
def sign_in(request):
    failure_limit, lock_seconds = _throttle_config()
    key = _throttle_key(request)
    record = cache.get(key) or {"count": 0, "until": 0.0}
    now = time.time()
    if record["count"] >= failure_limit and record["until"] > now:
        raise Throttled(wait=max(1, int(record["until"] - now)))
    if record["until"] <= now:
        record = {"count": 0, "until": 0.0}

    body = LoginInput(data=request.data if isinstance(request.data, dict) else {})
    if not body.is_valid():
        return Response(
            {
                "code": "validation_error",
                "detail": "Check the form.",
                "fields": body.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    credentials = body.validated_data
    user = authenticate(request, **credentials)
    if user is None or not user.is_active:
        _record_failure(key, record["count"] + 1, now + lock_seconds, lock_seconds)
        return Response(
            {"code": "invalid_credentials", "detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    cache.delete(key)
    login(request, user)
    rotate_token(request)
    return Response({**identity(request.user), "csrfToken": get_token(request)})


@api_view(["GET"])
@permission_classes([AllowAny])
def me(request):
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        return Response(
            {"code": "unauthenticated", "detail": "Authentication credentials were not provided."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    return Response(identity(user))


@api_view(["POST"])
@permission_classes([AllowAny])
def sign_out(request):
    logout(request)
    return Response({})


csrf.csrf_exempt = False
sign_in.csrf_exempt = False
sign_out.csrf_exempt = False

__all__ = ["identity", "csrf", "sign_in", "me", "sign_out"]
