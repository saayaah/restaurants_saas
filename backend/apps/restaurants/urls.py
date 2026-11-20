from django.urls import path

from .views import (
    AdminOwnerPhoneView,
    RestaurantBrandingView,
    RestaurantProfileView,
    RestaurantSettingsView,
    AdminRegistrationDetailView,
    AdminRegistrationListView,
    AdminRestaurantStatusView,
    AdminSupportDecisionView,
    AdminSupportListView,
    RegistrationStatusView,
    StaffView,
    StaffStatusView,
    StaffPasswordView,
    SupportRequestView,
)

from .org_views import (
    AdminLinkBranchView,
    AdminOrganizationListView,
    BranchDetailView,
    BranchListView,
    BranchOrderingView,
    OrganizationManagerDeactivateView,
    OrganizationManagersView,
    OrganizationView,
)

urlpatterns = [
    path("restaurant/profile/", RestaurantProfileView.as_view(), name="restaurant-profile"),
    path("restaurant/settings/", RestaurantSettingsView.as_view(), name="restaurant-settings"),
    path("restaurant/branding/", RestaurantBrandingView.as_view(), name="restaurant-branding"),
    path("restaurant/registration-status/", RegistrationStatusView.as_view(), name="registration-status"),
    path("restaurant/staff/", StaffView.as_view(), name="staff"),
    path("restaurant/staff/<uuid:pk>/status/", StaffStatusView.as_view(), name="staff-status"),
    path("restaurant/staff/<uuid:pk>/password/", StaffPasswordView.as_view(), name="staff-password"),
    path("support-requests/", SupportRequestView.as_view(), name="support-requests"),
    path("organization/", OrganizationView.as_view(), name="organization"),
    path("organization/managers/", OrganizationManagersView.as_view(), name="organization-managers"),
    path("organization/managers/<uuid:pk>/deactivate/", OrganizationManagerDeactivateView.as_view(), name="organization-manager-deactivate"),
    path("organization/branches/", BranchListView.as_view(), name="organization-branches"),
    path("organization/branches/<uuid:pk>/", BranchDetailView.as_view(), name="organization-branch-detail"),
    path("organization/branches/<uuid:pk>/<str:action>/", BranchOrderingView.as_view(), name="organization-branch-ordering"),
    path("admin/organizations/", AdminOrganizationListView.as_view(), name="admin-organizations"),
    path("admin/organizations/<uuid:pk>/branches/", AdminLinkBranchView.as_view(), name="admin-organization-link-branch"),
    path("admin/registrations/", AdminRegistrationListView.as_view(), name="admin-registrations"),
    path("admin/registrations/<uuid:pk>/", AdminRegistrationDetailView.as_view(), name="admin-registration-detail"),
    path("admin/registrations/<uuid:pk>/owner-phone/", AdminOwnerPhoneView.as_view(), name="admin-owner-phone"),
    path("admin/restaurants/<uuid:pk>/<str:action>/", AdminRestaurantStatusView.as_view(), name="admin-restaurant-status"),
    path("admin/support-requests/", AdminSupportListView.as_view(), name="admin-support-requests"),
    path("admin/support-requests/<uuid:pk>/decision/", AdminSupportDecisionView.as_view(), name="admin-support-decision"),
]
