from django.db import connection
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import ServiceError


class ServiceAwareAPIView(APIView):
    """Turns ServiceError into the standard error body: {"error": {"code", "message"}}."""

    def handle_exception(self, exc):
        if isinstance(exc, ServiceError):
            body = {"code": exc.code, "message": exc.message}
            if exc.details is not None:
                body["details"] = exc.details
            return Response({"error": body}, status=exc.status)
        return super().handle_exception(exc)


class HealthView(APIView):
    """Public health check. Errors are not returned, so no connection details leak."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            database_ok = True
        except Exception:  # noqa: BLE001
            database_ok = False

        if database_ok:
            return Response({"status": "ok", "database": "ok"}, status=200)
        return Response({"status": "degraded", "database": "unavailable"}, status=503)
