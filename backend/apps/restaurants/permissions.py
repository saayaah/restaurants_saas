import uuid

from rest_framework.permissions import BasePermission

from apps.core.errors import ServiceError

from .models import RestaurantMembership


class IsPlatformAdmin(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_platform_admin)


def _resolve_branch(user, branch_id):
    """Return (branch, membership) if this user may work on the branch. Otherwise 404, so existence is not revealed."""
    try:
        pk = uuid.UUID(str(branch_id))
    except ValueError:
        raise ServiceError("NOT_FOUND", "Branch not found.", 404)
    from .models import Restaurant

    branch = Restaurant.objects.filter(pk=pk).first()
    if branch is None:
        raise ServiceError("NOT_FOUND", "Branch not found.", 404)

    # Organization owner: every branch of their organization.
    if branch.organization_id is not None:
        org_membership = RestaurantMembership.objects.filter(
            user=user, role=RestaurantMembership.Role.ORG_OWNER, is_active=True,
            organization_id=branch.organization_id,
        ).first()
        if org_membership is not None:
            # Unsaved membership, used only so existing views read request.membership.restaurant as before.
            return branch, RestaurantMembership(
                user=user, restaurant=branch, role=RestaurantMembership.Role.OWNER, is_active=True
            )

    # Branch manager or owner of this branch only.
    membership = RestaurantMembership.objects.filter(
        user=user, restaurant=branch, is_active=True,
        role__in=[RestaurantMembership.Role.OWNER, RestaurantMembership.Role.BRANCH_MANAGER],
    ).first()
    if membership is not None:
        return branch, membership

    raise ServiceError("NOT_FOUND", "Branch not found.", 404)


class IsRestaurantOwner(BasePermission):
    """Grants access to owner-level pages.

    - Owner (independent restaurant): their own restaurant, as before. A branch header is optional.
    - Organization owner: any branch of their organization, chosen with the X-Restaurant-Id header.
    - Branch manager: only the branches assigned to them, chosen with the same header.

    Sets request.membership so existing views keep working. The branch is always checked on the server.
    """

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False

        branch_id = request.headers.get("X-Restaurant-Id")
        if branch_id:
            _branch, membership = _resolve_branch(user, branch_id)
            request.membership = membership
            return True

        membership = (
            RestaurantMembership.objects.select_related("restaurant")
            .filter(user=user, role=RestaurantMembership.Role.OWNER, is_active=True)
            .first()
        )
        if membership is not None:
            request.membership = membership
            return True

        if RestaurantMembership.objects.filter(
            user=user, is_active=True,
            role__in=[RestaurantMembership.Role.ORG_OWNER, RestaurantMembership.Role.BRANCH_MANAGER],
        ).exists():
            raise ServiceError("BRANCH_REQUIRED", "Choose a branch first.", 400)
        return False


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
