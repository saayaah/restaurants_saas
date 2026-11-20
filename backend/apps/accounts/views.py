from django.contrib.auth import authenticate
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.restaurants import services as restaurant_services
from apps.restaurants.models import RestaurantMembership

from . import services
from .serializers import SignupEmailSerializer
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
        from django.conf import settings as django_settings

        steps = ["EMAIL_CODE"]
        if django_settings.REGISTRATION_PHONE_CODE_REQUIRED:
            steps = ["PHONE_CODE", "EMAIL_CODE"]
        return Response({"status": "VERIFICATION_REQUIRED", "steps": steps}, status=201)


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
        from . import throttle

        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        phone = data.validated_data["phone"]
        ip = request.META.get("REMOTE_ADDR", "")
        # Checked before the password, so a locked account gives no hint about the password.
        throttle.check_locked(phone=phone, ip=ip)
        user = authenticate(
            request,
            username=phone,
            password=data.validated_data["password"],
        )
        if user is None:
            throttle.record_failure(phone=phone, ip=ip)
            raise ServiceError("INVALID_CREDENTIALS", "Phone number or password is incorrect.", 401)
        throttle.clear(phone=phone)
        if not user.is_active:
            raise ServiceError("ACCOUNT_DISABLED", "This account cannot sign in. Contact platform support.", 403)
        if not services.can_log_in(user):
            raise ServiceError("ACCOUNT_NOT_VERIFIED", "Confirm your email to sign in. Check your inbox for the verification code, or request a new one.", 403)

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


class PasswordForgotView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        if email:
            services.request_password_reset(email=email)
        return Response(
            {"status": "CHECK_EMAIL", "message": "If an account uses this email, a reset code has been sent."},
            status=200,
        )


class PasswordResetView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        services.reset_password(
            email=str(request.data.get("email", "")),
            code=str(request.data.get("code", "")),
            new_password=str(request.data.get("new_password", "")),
        )
        return Response({"status": "PASSWORD_RESET"}, status=200)


class SignupEmailCodeView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = SignupEmailSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.start_signup_email(email=data.validated_data["email"], phone=data.validated_data["phone"])
        return Response({"status": "CODE_SENT", "message": "We sent a 6-digit code to your email."}, status=200)


class SignupPhoneCodeView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        from django.conf import settings as django_settings

        if not getattr(django_settings, "REGISTRATION_PHONE_CODE_REQUIRED", False):
            raise ServiceError(
                "SMS_NOT_CONNECTED",
                "Phone verification is not available yet. You can continue without it.",
                503,
            )
        raise ServiceError("SMS_NOT_CONNECTED", "Phone verification is not available yet.", 503)


class PublicConfigView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        from django.conf import settings as django_settings

        return Response({
            "phone_verification_required": bool(getattr(django_settings, "REGISTRATION_PHONE_CODE_REQUIRED", False)),
        })
