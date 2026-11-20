from django.db.models import Count

from apps.accounts.phone import mask_phone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView

from . import org_services as services
from .models import Organization, Restaurant, RestaurantMembership
from .org_permissions import IsOrganizationOwner
from .org_serializers import (
    BranchCreateSerializer,
    BranchUpdateSerializer,
    LinkBranchSerializer,
    ManagerAssignSerializer,
    OrganizationCreateSerializer,
    OrganizationUpdateSerializer,
)
from .permissions import IsPlatformAdmin


def organization_summary(organization):
    return {
        "id": str(organization.id),
        "name": organization.name,
        "owner_id": str(organization.owner_id) if organization.owner_id else None,
    }


def branch_summary(branch):
    return {
        "id": str(branch.id),
        "name": branch.name,
        "city": branch.city,
        "state": branch.state,
        "pincode": branch.pincode,
        "country": branch.country,
        "status": branch.status,
        "accepts_orders": branch.accepts_orders,
    }


class OrganizationView(ServiceAwareAPIView):
    """The organization owner's own chain: read and rename."""

    permission_classes = [IsAuthenticated, IsOrganizationOwner]

    def get(self, request):
        return Response(organization_summary(request.organization))

    def patch(self, request):
        data = OrganizationUpdateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        organization = services.update_organization(
            organization=request.organization, name=data.validated_data["name"], actor=request.user
        )
        return Response(organization_summary(organization))


class BranchListView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationOwner]

    def get(self, request):
        branches = Restaurant.objects.filter(organization=request.organization).order_by("name")
        return Response({"branches": [branch_summary(b) for b in branches]})

    def post(self, request):
        data = BranchCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        branch = services.create_branch(
            organization=request.organization, data=data.validated_data, actor=request.user
        )
        return Response(branch_summary(branch), status=201)


class BranchDetailView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationOwner]

    def patch(self, request, pk):
        data = BranchUpdateSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        branch = services.update_branch(
            organization=request.organization, restaurant_id=pk, data=data.validated_data, actor=request.user
        )
        return Response(branch_summary(branch))


class BranchOrderingView(ServiceAwareAPIView):
    """POST .../activate/ lets the branch take orders again. POST .../deactivate/ pauses new orders."""

    permission_classes = [IsAuthenticated, IsOrganizationOwner]
    ACTIONS = {"activate": True, "deactivate": False}

    def post(self, request, pk, action):
        if action not in self.ACTIONS:
            raise ServiceError("UNKNOWN_ACTION", "Unknown action.", 404)
        branch = services.set_branch_accepting(
            organization=request.organization, restaurant_id=pk, accepting=self.ACTIONS[action], actor=request.user
        )
        return Response(branch_summary(branch))


class AdminOrganizationListView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        organizations = Organization.objects.annotate(branch_count=Count("branches")).order_by("name")
        return Response({"organizations": [
            {**organization_summary(o), "branch_count": o.branch_count} for o in organizations
        ]})

    def post(self, request):
        data = OrganizationCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        organization = services.create_organization(
            name=data.validated_data["name"], owner_phone=data.validated_data["owner_phone"], actor=request.user
        )
        return Response(organization_summary(organization), status=201)


class AdminLinkBranchView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request, pk):
        organization = Organization.objects.filter(pk=pk).first()
        if organization is None:
            raise ServiceError("NOT_FOUND", "Organization not found.", 404)
        data = LinkBranchSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        restaurant = services.link_branch(
            organization=organization, restaurant_id=data.validated_data["restaurant_id"], actor=request.user
        )
        return Response(branch_summary(restaurant))


class OrganizationManagersView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationOwner]

    def get(self, request):
        memberships = (
            RestaurantMembership.objects.select_related("user", "restaurant")
            .filter(role=RestaurantMembership.Role.BRANCH_MANAGER, restaurant__organization=request.organization)
            .order_by("restaurant__name")
        )
        return Response({"managers": [
            {
                "id": str(m.id),
                "name": m.user.full_name,
                "phone": mask_phone(m.user.phone),
                "restaurant_id": str(m.restaurant_id),
                "restaurant_name": m.restaurant.name,
                "is_active": m.is_active,
            }
            for m in memberships
        ]})

    def post(self, request):
        data = ManagerAssignSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        membership, created = services.assign_branch_manager(
            organization=request.organization,
            phone=data.validated_data["phone"],
            restaurant_id=data.validated_data["restaurant_id"],
            actor=request.user,
        )
        return Response(
            {"id": str(membership.id), "restaurant_id": str(membership.restaurant_id), "is_active": membership.is_active},
            status=201 if created else 200,
        )


class OrganizationManagerDeactivateView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationOwner]

    def post(self, request, pk):
        membership = services.deactivate_branch_manager(
            organization=request.organization, membership_id=pk, actor=request.user
        )
        return Response({"id": str(membership.id), "is_active": False})
