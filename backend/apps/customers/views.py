from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.tables.services import resolve_token

from . import services
from .serializers import ConfirmCodeSerializer, StartCheckSerializer


def _restaurant_for(token):
    qr = resolve_token(token)
    if qr is None:
        raise ServiceError("NOT_FOUND", "This link is not valid.", 404)
    return qr.restaurant


class PublicAPIView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []


class StartCheckView(PublicAPIView):
    def post(self, request, token):
        restaurant = _restaurant_for(token)
        data = StartCheckSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        attempt = services.start_check(restaurant=restaurant, phone=data.validated_data["phone"])
        return Response(
            {"check_id": str(attempt.id), "expires_in": 300, "resend_in": 60, "max_sends": services.MAX_SENDS},
            status=201,
        )


class ResendCodeView(PublicAPIView):
    def post(self, request, token, check_id):
        restaurant = _restaurant_for(token)
        attempt = services.resend_code(restaurant=restaurant, attempt_id=check_id)
        return Response({"check_id": str(attempt.id), "sends": attempt.sends}, status=200)


class ConfirmCodeView(PublicAPIView):
    def post(self, request, token, check_id):
        restaurant = _restaurant_for(token)
        data = ConfirmCodeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        verification_token = services.confirm_code(
            restaurant=restaurant, attempt_id=check_id, code=data.validated_data["code"]
        )
        return Response({"verification_token": verification_token, "expires_in": services.TOKEN_MAX_AGE_SECONDS})
