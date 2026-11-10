from django.contrib.auth import authenticate
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.restaurants import services as restaurant_services
from apps.restaurants.models import RestaurantMembership

from . import services
from .phone import mask_phone
from .serializers import (
    LoginSerializer,
    RegisterOwnerSerializer,
    ResendSerializer,
    VerifyEmailSerializer,
    VerifyPhoneSerializer,
)


class RegisterStartView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = RegisterOwnerSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        restaurant_services.register_owner(**data.validated_data)
        return Response({"status": "VERIFICATION_REQUIRED"}, status=201)


class RegisterResendView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = ResendSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.resend_code(**data.validated_data)
        return Response({"status": "SENT_IF_ELIGIBLE"}, status=200)


class VerifyPhoneView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = VerifyPhoneSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.verify_phone(**data.validated_data)
        return Response({"status": "PHONE_VERIFIED"}, status=200)


class VerifyEmailView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = VerifyEmailSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.verify_email(**data.validated_data)
        return Response({"status": "EMAIL_VERIFIED"}, status=200)


class LoginView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=data.validated_data["phone"],
            password=data.validated_data["password"],
        )
        if user is None:
            raise ServiceError("INVALID_CREDENTIALS", "Phone number or password is incorrect.", 401)
        if not user.is_active:
            raise ServiceError("ACCOUNT_DISABLED", "This account cannot sign in. Contact platform support.", 403)
        if not services.can_log_in(user):
            raise ServiceError("ACCOUNT_NOT_VERIFIED", "Finish verifying your phone and email to sign in.", 403)

        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)}, status=200)


class MeView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = (
            RestaurantMembership.objects.select_related("restaurant")
            .filter(user=request.user, is_active=True)
        )
        return Response(
            {
                "id": str(request.user.id),
                "phone": mask_phone(request.user.phone),
                "email": request.user.email,
                "is_platform_admin": request.user.is_platform_admin,
                "memberships": [
                    {
                        "restaurant_id": str(m.restaurant_id),
                        "restaurant_name": m.restaurant.name,
                        "restaurant_status": m.restaurant.status,
                        "role": m.role,
                    }
                    for m in memberships
                ],
            }
        )
