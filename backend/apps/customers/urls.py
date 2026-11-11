from django.urls import path

from .views import ConfirmCodeView, ResendCodeView, StartCheckView

urlpatterns = [
    path("public/r/<str:token>/verification/", StartCheckView.as_view(), name="public-verification-start"),
    path(
        "public/r/<str:token>/verification/<uuid:check_id>/resend/",
        ResendCodeView.as_view(),
        name="public-verification-resend",
    ),
    path(
        "public/r/<str:token>/verification/<uuid:check_id>/confirm/",
        ConfirmCodeView.as_view(),
        name="public-verification-confirm",
    ),
]
