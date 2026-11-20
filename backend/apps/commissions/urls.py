from django.urls import path

from .views import (
    AdminGenerateStatementsView,
    AdminPlatformStatsView,
    AdminRestaurantCommissionView,
    AdminSettlementRejectView,
    AdminSettlementsView,
    AdminSettlementVerifyView,
    OwnerCommissionSummaryView,
    OwnerStatementPaymentView,
)

urlpatterns = [
    path("restaurant/commissions/summary/", OwnerCommissionSummaryView.as_view(), name="commission-summary"),
    path("restaurant/statements/<uuid:pk>/payment/", OwnerStatementPaymentView.as_view(), name="statement-payment"),
    path("admin/platform/stats/", AdminPlatformStatsView.as_view(), name="admin-platform-stats"),
    path("admin/restaurants/<uuid:pk>/commissions/", AdminRestaurantCommissionView.as_view(), name="admin-restaurant-commissions"),
    path("admin/statements/generate/", AdminGenerateStatementsView.as_view(), name="admin-generate-statements"),
    path("admin/settlements/", AdminSettlementsView.as_view(), name="admin-settlements"),
    path("admin/settlements/<uuid:pk>/verify/", AdminSettlementVerifyView.as_view(), name="admin-settlement-verify"),
    path("admin/settlements/<uuid:pk>/reject/", AdminSettlementRejectView.as_view(), name="admin-settlement-reject"),
]
