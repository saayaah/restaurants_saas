from rest_framework_simplejwt.views import TokenRefreshView

from django.urls import path

from .views import PasswordForgotView, PasswordResetView, PublicConfigView, SignupEmailCodeView, SignupPhoneCodeView, LoginView, MeView, RegisterResendView, RegisterStartView, VerifyEmailView, VerifyPhoneView

urlpatterns = [
    path("auth/register/start/", RegisterStartView.as_view(), name="register-start"),
    path("auth/register/resend/", RegisterResendView.as_view(), name="register-resend"),
    path("auth/verify-phone/", VerifyPhoneView.as_view(), name="verify-phone"),
    path("auth/verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/password/forgot/", PasswordForgotView.as_view(), name="password-forgot"),
    path("auth/signup/email-code/", SignupEmailCodeView.as_view(), name="signup-email-code"),
    path("auth/signup/phone-code/", SignupPhoneCodeView.as_view(), name="signup-phone-code"),
    path("public/config/", PublicConfigView.as_view(), name="public-config"),
    path("auth/password/reset/", PasswordResetView.as_view(), name="password-reset"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("account/me/", MeView.as_view(), name="me"),
]
