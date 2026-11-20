from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import PhoneAccessLog, User
from apps.accounts.phone import mask_email, mask_phone
from apps.core import audit
from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView

from . import services
from .models import Restaurant, RestaurantMembership, RestaurantStatusHistory, SupportRequest
from .permissions import IsPlatformAdmin, IsRestaurantOwner
from .base import OwnerAPIView
from .serializers import (
    StaffPasswordSerializer,
    StaffStatusSerializer,
    ProfileSerializer,
    ReconsiderationSerializer,
    SettingsSerializer,
    StaffCreateSerializer,
    StatusReasonSerializer,
    SupportDecisionSerializer,
)

ACTION_TO_STATUS = {
    "approve": Restaurant.Status.ACTIVE,
    "reject": Restaurant.Status.REJECTED,
    "suspend": Restaurant.Status.SUSPENDED,
    "reactivate": Restaurant.Status.ACTIVE,
    "restrict": Restaurant.Status.RESTRICTED,   # Phase 7: manual restriction for unpaid commission
}


def _owner_membership(restaurant):
    return (
        RestaurantMembership.objects.select_related("user")
        .filter(restaurant=restaurant, role=RestaurantMembership.Role.OWNER)
        .first()
    )


def _registration_summary(restaurant):
    owner = _owner_membership(restaurant)
    return {
        "id": str(restaurant.id),
        "name": restaurant.name,
        "status": restaurant.status,
        "submitted_at": restaurant.submitted_at,
        "decided_at": restaurant.decided_at,
        "owner": {
            "phone": mask_phone(owner.user.phone) if owner else "",
            "email": mask_email(owner.user.email) if owner and owner.user.email else "",
        },
    }


# ---------- Owner ----------


def _profile(restaurant):
    return {
        "id": str(restaurant.id),
        "name": restaurant.name,
        "description": restaurant.description,
        "status": restaurant.status,
    }


def _settings(restaurant):
    return {
        "enabled_modes": restaurant.enabled_modes,
        "accepts_orders": restaurant.accepts_orders,
        "bill_request_enabled": restaurant.bill_request_enabled,
    }


class RestaurantProfileView(OwnerAPIView):
    """Restaurant name and description. Allowed in any status, so setup can happen before approval."""

    def get(self, request):
        return Response(_profile(self.restaurant))

    def patch(self, request):
        data = ProfileSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        restaurant = services.update_profile(
            restaurant=self.restaurant, actor=request.user, changes=data.validated_data
        )
        return Response(_profile(restaurant))


class RestaurantSettingsView(OwnerAPIView):
    def get(self, request):
        return Response(_settings(self.restaurant))

    def patch(self, request):
        data = SettingsSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        restaurant = services.update_settings(
            restaurant=self.restaurant, actor=request.user, changes=data.validated_data
        )
        return Response(_settings(restaurant))


class RegistrationStatusView(ServiceAwareAPIView):
    """Owner's own registration status. The restaurant comes from the membership only."""

    permission_classes = [IsAuthenticated, IsRestaurantOwner]

    def get(self, request):
        restaurant = request.membership.restaurant
        return Response(
            {
                "restaurant_id": str(restaurant.id),
                "name": restaurant.name,
                "status": restaurant.status,
                "submitted_at": restaurant.submitted_at,
                "decided_at": restaurant.decided_at,
                "rejection_reason": restaurant.rejection_reason,
                "suspension_reason": restaurant.suspension_reason,
            }
        )


class StaffView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsRestaurantOwner]

    def get(self, request):
        staff = (
            RestaurantMembership.objects.select_related("user")
            .filter(restaurant=request.membership.restaurant, role=RestaurantMembership.Role.KITCHEN)
        )
        return Response(
            [
                {
                    "id": str(m.user_id),
                    "name": m.user.full_name,
                    "phone": mask_phone(m.user.phone),
                    "is_active": m.is_active,
                    "phone_verified": m.user.phone_verified_at is not None,
                }
                for m in staff
            ]
        )

    def post(self, request):
        data = StaffCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = services.create_staff_account(
            restaurant=request.membership.restaurant,
            name=data.validated_data["name"],
            phone=data.validated_data["phone"],
            password=data.validated_data["password"],
            actor=request.user,
        )
        return Response({"id": str(user.id), "status": "ACTIVE"}, status=201)


class StaffStatusView(OwnerAPIView):
    def post(self, request, pk):
        data = StaffStatusSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.set_staff_active(restaurant=self.restaurant, user_id=pk,
                                  is_active=data.validated_data["is_active"], actor=request.user)
        return Response({"id": str(pk), "is_active": data.validated_data["is_active"]})


class StaffPasswordView(OwnerAPIView):
    def post(self, request, pk):
        data = StaffPasswordSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.reset_staff_password(restaurant=self.restaurant, user_id=pk,
                                      password=data.validated_data["password"], actor=request.user)
        return Response({"id": str(pk), "status": "PASSWORD_RESET"})


class SupportRequestView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsRestaurantOwner]

    def get(self, request):
        requests = SupportRequest.objects.filter(restaurant=request.membership.restaurant)
        return Response(
            [
                {
                    "id": str(r.id),
                    "category": r.category,
                    "subject": r.subject,
                    "status": r.status,
                    "decision": r.decision,
                    "decision_reason": r.decision_reason,
                    "created_at": r.created_at,
                    "decided_at": r.decided_at,
                }
                for r in requests
            ]
        )

    def post(self, request):
        data = ReconsiderationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        support = services.submit_reconsideration(
            restaurant=request.membership.restaurant,
            actor=request.user,
            subject=data.validated_data["subject"],
            body=data.validated_data["body"],
        )
        return Response({"id": str(support.id), "status": support.status}, status=201)


# ---------- Super Admin ----------


class AdminRegistrationListView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        restaurants = Restaurant.objects.all().order_by("submitted_at")
        status = request.query_params.get("status")
        if status:
            restaurants = restaurants.filter(status=status)
        return Response([_registration_summary(r) for r in restaurants])


class AdminRegistrationDetailView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request, pk):
        restaurant = Restaurant.objects.filter(pk=pk).first()
        if restaurant is None:
            raise ServiceError("NOT_FOUND", "Restaurant not found.", 404)
        history = RestaurantStatusHistory.objects.filter(restaurant=restaurant)
        data = _registration_summary(restaurant)
        data.update(
            {
                "description": restaurant.description,
                "rejection_reason": restaurant.rejection_reason,
                "suspension_reason": restaurant.suspension_reason,
                "history": [
                    {
                        "from_status": h.from_status,
                        "to_status": h.to_status,
                        "reason": h.reason,
                        "changed_at": h.changed_at,
                    }
                    for h in history
                ],
            }
        )
        return Response(data)


class AdminOwnerPhoneView(ServiceAwareAPIView):
    """Full owner phone number. Every call is logged with the administrator and time (D-011b)."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request, pk):
        restaurant = Restaurant.objects.filter(pk=pk).first()
        owner = _owner_membership(restaurant) if restaurant else None
        if owner is None:
            raise ServiceError("NOT_FOUND", "Owner not found.", 404)

        screen = request.query_params.get("screen", PhoneAccessLog.Screen.REGISTRATION_REVIEW)
        if screen not in PhoneAccessLog.Screen.values:
            raise ServiceError("INVALID_SCREEN", "Unknown review screen.", 400)

        log = PhoneAccessLog.objects.create(
            administrator=request.user,
            owner_user=owner.user,
            restaurant=restaurant,
            screen=screen,
        )
        audit.record(
            action="OWNER_PHONE_VIEWED",
            entity_type="restaurant",
            entity_id=restaurant.id,
            actor=request.user,
            restaurant_id=restaurant.id,
            after={"screen": screen, "access_id": str(log.id)},
        )
        return Response(
            {"phone": owner.user.phone, "access_id": str(log.id), "accessed_at": log.accessed_at}
        )


class AdminRestaurantStatusView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request, pk, action):
        to_status = ACTION_TO_STATUS.get(action)
        if to_status is None:
            raise ServiceError("UNKNOWN_ACTION", "Unknown status action.", 404)
        data = StatusReasonSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        restaurant = services.change_status(
            restaurant_id=pk,
            to_status=to_status,
            actor=request.user,
            reason=data.validated_data["reason"],
        )
        return Response({"id": str(restaurant.id), "status": restaurant.status})


class AdminSupportListView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        requests = SupportRequest.objects.select_related("restaurant")
        category = request.query_params.get("category")
        status = request.query_params.get("status")
        if category:
            requests = requests.filter(category=category)
        if status:
            requests = requests.filter(status=status)
        return Response(
            [
                {
                    "id": str(r.id),
                    "restaurant_id": str(r.restaurant_id),
                    "restaurant_name": r.restaurant.name,
                    "restaurant_status": r.restaurant.status,
                    "category": r.category,
                    "subject": r.subject,
                    "body": r.body,
                    "status": r.status,
                    "decision": r.decision,
                    "created_at": r.created_at,
                }
                for r in requests
            ]
        )


class AdminSupportDecisionView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request, pk):
        data = SupportDecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        support = services.decide_reconsideration(
            request_id=pk,
            actor=request.user,
            decision=data.validated_data["decision"],
            reason=data.validated_data["reason"],
            to_status=data.validated_data.get("to_status"),
        )
        return Response({"id": str(support.id), "decision": support.decision, "status": support.status})



class RestaurantBrandingView(OwnerAPIView):
    """Look and feel for the guest pages. Available to the owner in any status, so setup can start early."""

    def get(self, request):
        from . import branding as brand

        return Response(brand.merged(self.restaurant.branding))

    def patch(self, request):
        from . import branding as brand

        allowed = set(brand.DEFAULTS.keys())
        changes = {k: v for k, v in request.data.items() if k in allowed}
        if "setup_done" in changes:
            changes["setup_done"] = bool(changes["setup_done"])
        restaurant = services.update_branding(restaurant=self.restaurant, actor=request.user, changes=changes)
        return Response(brand.merged(restaurant.branding))
