from django.urls import path

from .owner_views import SessionDetailView, SessionListView
from .views import (
    SessionCheckResendView,
    SessionCheckView,
    SessionConfirmView,
    SessionOrdersView,
    SessionView,
)

urlpatterns = [
    path("public/r/<str:token>/session/checks/", SessionCheckView.as_view(), name="session-check"),
    path("public/r/<str:token>/session/checks/<uuid:check_id>/resend/", SessionCheckResendView.as_view(), name="session-check-resend"),
    path("public/r/<str:token>/session/checks/<uuid:check_id>/confirm/", SessionConfirmView.as_view(), name="session-check-confirm"),
    path("public/r/<str:token>/session/", SessionView.as_view(), name="session"),
    path("public/r/<str:token>/session/orders/", SessionOrdersView.as_view(), name="session-orders"),
    path("restaurant/sessions/", SessionListView.as_view(), name="owner-sessions"),
    path("restaurant/sessions/<uuid:pk>/", SessionDetailView.as_view(), name="owner-session-detail"),
]
