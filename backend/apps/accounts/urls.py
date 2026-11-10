from rest_framework_simplejwt.views import TokenRefreshView

from django.urls import path

from .views import LoginView, MeView, RegisterResendView, RegisterStartView, VerifyEmailView, VerifyPhoneView

urlpatterns = [
    path("auth/register/start/", RegisterStartView.as_view(), name="register-start"),
    path("auth/register/resend/", RegisterResendView.as_view(), name="register-resend"),
    path("auth/verify-phone/", VerifyPhoneView.as_view(), name="verify-phone"),
    path("auth/verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("account/me/", MeView.as_view(), name="me"),
]
