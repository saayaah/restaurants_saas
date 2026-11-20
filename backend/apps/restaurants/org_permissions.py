from rest_framework.permissions import BasePermission

from .models import RestaurantMembership


class IsOrganizationOwner(BasePermission):
    """Grants access only to an active organization-owner membership.
    Sets request.organization from the membership (tenant isolation). Clients never send an organization ID."""

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        membership = (
            RestaurantMembership.objects.select_related("organization")
            .filter(user=user, role=RestaurantMembership.Role.ORG_OWNER, is_active=True)
            .first()
        )
        if membership is None:
            return False
        request.organization_membership = membership
        request.organization = membership.organization
        return True
