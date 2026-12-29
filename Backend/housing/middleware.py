import logging
import uuid

from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware, logger as csrf_logger
from django.utils.log import log_response

logger = logging.getLogger("housing.requests")


class ApiCsrfViewMiddleware(CsrfViewMiddleware):
    def _reject(self, request, reason="CSRF verification failed. Request aborted."):
        if request.path.startswith("/api/"):
            response = JsonResponse(
                {"code": "csrf_failed", "detail": "CSRF verification failed. Refresh and try again."},
                status=403,
            )
            log_response(
                "Forbidden (%s): %s",
                reason,
                request.path,
                response=response,
                request=request,
                logger=csrf_logger,
            )
            return response
        return super()._reject(request, reason)


class RequestContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = uuid.uuid4().hex[:12]
        response = self.get_response(request)
        if request.method in {"POST", "PATCH", "PUT", "DELETE"} and request.path.startswith("/api/"):
            user = getattr(request, "user", None)
            actor_id = user.pk if user and getattr(user, "is_authenticated", False) else None
            logger.info(
                "request_id=%s actor_id=%s method=%s path=%s status=%s",
                request.request_id,
                actor_id,
                request.method,
                request.path,
                response.status_code,
            )
        return response
