from django.urls import path

from .views import (
    AdminOwnerPhoneView,
    RestaurantProfileView,
    RestaurantSettingsView,
    AdminRegistrationDetailView,
    AdminRegistrationListView,
    AdminRestaurantStatusView,
    AdminSupportDecisionView,
    AdminSupportListView,
    RegistrationStatusView,
    StaffView,
    SupportRequestView,
)

urlpatterns = [
    path("restaurant/profile/", RestaurantProfileView.as_view(), name="restaurant-profile"),
    path("restaurant/settings/", RestaurantSettingsView.as_view(), name="restaurant-settings"),
    path("restaurant/registration-status/", RegistrationStatusView.as_view(), name="registration-status"),
    path("restaurant/staff/", StaffView.as_view(), name="staff"),
    path("support-requests/", SupportRequestView.as_view(), name="support-requests"),
    path("admin/registrations/", AdminRegistrationListView.as_view(), name="admin-registrations"),
    path("admin/registrations/<uuid:pk>/", AdminRegistrationDetailView.as_view(), name="admin-registration-detail"),
    path("admin/registrations/<uuid:pk>/owner-phone/", AdminOwnerPhoneView.as_view(), name="admin-owner-phone"),
    path("admin/restaurants/<uuid:pk>/<str:action>/", AdminRestaurantStatusView.as_view(), name="admin-restaurant-status"),
    path("admin/support-requests/", AdminSupportListView.as_view(), name="admin-support-requests"),
    path("admin/support-requests/<uuid:pk>/decision/", AdminSupportDecisionView.as_view(), name="admin-support-decision"),
]
