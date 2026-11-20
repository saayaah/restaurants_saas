from django.urls import path

from .views import (
    BillPaymentView,
    BillRequestListView,
    BillRequestStatusView,
    BillVoidView,
    SessionBillView,
    SessionCloseView,
)

urlpatterns = [
    path("restaurant/bill-requests/", BillRequestListView.as_view(), name="bill-requests"),
    path("restaurant/bill-requests/<uuid:pk>/status/", BillRequestStatusView.as_view(), name="bill-request-status"),
    path("restaurant/sessions/<uuid:pk>/bill/", SessionBillView.as_view(), name="session-bill"),
    path("restaurant/sessions/<uuid:pk>/close/", SessionCloseView.as_view(), name="session-close"),
    path("restaurant/bills/<uuid:pk>/payments/", BillPaymentView.as_view(), name="bill-payment"),
    path("restaurant/bills/<uuid:pk>/void/", BillVoidView.as_view(), name="bill-void"),
]
