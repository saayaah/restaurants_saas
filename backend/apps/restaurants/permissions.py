from rest_framework.permissions import BasePermission

from .models import RestaurantMembership


class IsPlatformAdmin(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_platform_admin)


class IsRestaurantOwner(BasePermission):
    """Grants access only to an active owner membership.

    The restaurant is taken from the membership and attached to the request as
    request.membership. Views must never accept a restaurant ID from the client
    for owner actions (tenant isolation).
    """

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        membership = (
            RestaurantMembership.objects.select_related("restaurant")
            .filter(user=user, role=RestaurantMembership.Role.OWNER, is_active=True)
            .first()
        )
        if membership is None:
            return False
        request.membership = membership
        return True


class IsRestaurantStaff(BasePermission):
    """Owner or kitchen staff with an active membership. Sets request.membership."""

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        membership = (
            RestaurantMembership.objects.select_related("restaurant")
            .filter(user=user, is_active=True,
                    role__in=[RestaurantMembership.Role.OWNER, RestaurantMembership.Role.KITCHEN])
            .first()
        )
        if membership is None:
            return False
        request.membership = membership
        return True
