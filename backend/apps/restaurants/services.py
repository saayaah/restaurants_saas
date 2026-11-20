"""Business rules for restaurants: registration, status decisions, staff and reconsideration.

Every status change goes through change_status(), which enforces the allowed
transitions, requires a reason where the rules say so, and writes history and audit.
"""
from django.db import transaction
from django.utils import timezone

from apps.accounts import services as account_services
from apps.accounts.models import User
from apps.accounts.otp import issue_challenge
from apps.core import audit
from apps.core.errors import ServiceError

from .models import Restaurant, RestaurantMembership, RestaurantStatusHistory, SupportRequest

Status = Restaurant.Status
Role = RestaurantMembership.Role
Category = SupportRequest.Category
RequestStatus = SupportRequest.Status
Decision = SupportRequest.Decision

ALLOWED_TRANSITIONS = {
    Status.PENDING_APPROVAL: {Status.ACTIVE, Status.REJECTED},
    Status.REJECTED: {Status.PENDING_APPROVAL, Status.ACTIVE},  # reconsideration only (D-011)
    Status.ACTIVE: {Status.SUSPENDED, Status.RESTRICTED},
    Status.SUSPENDED: {Status.ACTIVE},
    Status.RESTRICTED: {Status.ACTIVE},
}
REASON_REQUIRED = {Status.REJECTED, Status.SUSPENDED, Status.RESTRICTED}
ACCOUNT_EXISTS_MESSAGE = (
    "These details cannot be used to create an account. "
    "If you already registered, sign in or contact platform support."
)


def is_accepting_orders(restaurant):
    """The single source of truth for whether new orders may be accepted (D-011)."""
    return restaurant.status == Status.ACTIVE and restaurant.accepts_orders


def register_owner(*, owner_name, phone, email, password, restaurant_name, licence_id, pincode, city, state,
                   country="India", restaurant_description=""):
    email = email.strip().lower()
    licence_id = licence_id.strip().upper()
    # A record created by the email step, with the email already verified, is completed here.
    pending = User.objects.filter(email=email, phone=phone, is_active=False, email_verified_at__isnull=False).first()
    if pending is None and (User.objects.filter(phone=phone).exists() or User.objects.filter(email=email).exists()):
        raise ServiceError("ACCOUNT_EXISTS", ACCOUNT_EXISTS_MESSAGE, 409)
    from django.conf import settings as django_settings

    if pending is not None and getattr(django_settings, "REGISTRATION_PHONE_CODE_REQUIRED", False) \
            and pending.phone_verified_at is None:
        raise ServiceError("PHONE_NOT_VERIFIED", "Verify your phone number before creating the account.", 422)
    if Restaurant.objects.filter(licence_id=licence_id).exists():
        raise ServiceError("LICENCE_EXISTS", "This licence ID is already registered. Contact support if it is yours.", 409)
    account_services.check_password(password, User(phone=phone, email=email))

    with transaction.atomic():
        if pending is not None:
            user = pending
            user.set_password(password)
            user.full_name = owner_name.strip()
            user.is_active = True
            user.save()
        else:
            user = User.objects.create_user(phone=phone, password=password, email=email)
            user.full_name = owner_name.strip()
            user.save(update_fields=["full_name", "updated_at"])
        restaurant = Restaurant.objects.create(
            name=restaurant_name.strip(),
            description=restaurant_description.strip(),
            status=Status.PENDING_APPROVAL,
            enabled_modes=["dine_in"],
            licence_id=licence_id,
            pincode=pincode.strip(),
            city=city.strip(),
            state=state,
            country=country,
        )
        RestaurantMembership.objects.create(user=user, restaurant=restaurant, role=Role.OWNER)
        # One code only (D-007 amended): the email. The phone is used for sign-in and recovery,
        # and is verified by SMS when recovery needs it.
        if pending is None:
            issue_challenge(user, account_services.PURPOSE_EMAIL, "EMAIL", email)
            if getattr(django_settings, "REGISTRATION_PHONE_CODE_REQUIRED", False):
                issue_challenge(user, account_services.PURPOSE_PHONE, "SMS", phone)
        audit.record(
            action="REGISTRATION_SUBMITTED",
            entity_type="restaurant",
            entity_id=restaurant.id,
            actor=user,
            restaurant_id=restaurant.id,
        )
    return restaurant


def change_status(*, restaurant_id, to_status, actor, reason=""):
    if not actor.is_platform_admin:
        raise ServiceError("FORBIDDEN", "Only platform administrators can change restaurant status.", 403)

    reason = (reason or "").strip()
    with transaction.atomic():
        restaurant = Restaurant.objects.select_for_update().filter(pk=restaurant_id).first()
        if restaurant is None:
            raise ServiceError("NOT_FOUND", "Restaurant not found.", 404)

        from_status = restaurant.status
        if to_status not in ALLOWED_TRANSITIONS.get(from_status, set()):
            raise ServiceError(
                "INVALID_STATUS_TRANSITION",
                f"A restaurant cannot move from {from_status} to {to_status}.",
                409,
            )
        if to_status in REASON_REQUIRED and not reason:
            raise ServiceError("REASON_REQUIRED", "A reason is required for this decision.", 422)

        now = timezone.now()
        restaurant.status = to_status
        restaurant.decided_at = now
        restaurant.decided_by = actor
        if to_status == Status.REJECTED:
            restaurant.rejection_reason = reason
        if to_status in {Status.SUSPENDED, Status.RESTRICTED}:
            restaurant.suspension_reason = reason
        restaurant.save()

        RestaurantStatusHistory.objects.create(
            restaurant=restaurant,
            from_status=from_status,
            to_status=to_status,
            actor=actor,
            reason=reason,
        )
        audit.record(
            action="RESTAURANT_STATUS_CHANGED",
            entity_type="restaurant",
            entity_id=restaurant.id,
            actor=actor,
            restaurant_id=restaurant.id,
            before={"status": from_status},
            after={"status": to_status},
            reason=reason,
        )
    return restaurant


def create_staff_account(*, restaurant, name, phone, password, actor):
    """Owner adds a kitchen account with a first password. The staff member signs in with phone and password."""
    if User.objects.filter(phone=phone).exists():
        raise ServiceError("ACCOUNT_EXISTS", ACCOUNT_EXISTS_MESSAGE, 409)
    account_services.check_password(password, User(phone=phone))
    with transaction.atomic():
        user = User(phone=phone, full_name=name.strip())
        user.set_password(password)
        user.save()
        RestaurantMembership.objects.create(user=user, restaurant=restaurant, role=Role.KITCHEN)
        audit.record(
            action="STAFF_ACCOUNT_CREATED",
            entity_type="membership",
            entity_id=user.id,
            actor=actor,
            restaurant_id=restaurant.id,
        )
    return user


def _kitchen_membership(restaurant, user_id):
    membership = (
        RestaurantMembership.objects.select_related("user")
        .filter(restaurant=restaurant, user_id=user_id, role=Role.KITCHEN)
        .first()
    )
    if membership is None:
        raise ServiceError("NOT_FOUND", "Kitchen account not found.", 404)
    return membership


def set_staff_active(*, restaurant, user_id, is_active, actor):
    with transaction.atomic():
        membership = _kitchen_membership(restaurant, user_id)
        membership.is_active = is_active
        membership.save(update_fields=["is_active"])
        membership.user.is_active = is_active
        membership.user.save(update_fields=["is_active", "updated_at"])
        audit.record(
            action="STAFF_ACCOUNT_ACTIVATED" if is_active else "STAFF_ACCOUNT_DEACTIVATED",
            entity_type="membership",
            entity_id=membership.user_id,
            actor=actor,
            restaurant_id=restaurant.id,
        )
    return membership


def reset_staff_password(*, restaurant, user_id, password, actor):
    with transaction.atomic():
        membership = _kitchen_membership(restaurant, user_id)
        account_services.check_password(password, membership.user)
        membership.user.set_password(password)
        membership.user.save(update_fields=["password", "updated_at"])
        audit.record(
            action="STAFF_PASSWORD_RESET",
            entity_type="membership",
            entity_id=membership.user_id,
            actor=actor,
            restaurant_id=restaurant.id,
        )
    return membership


def submit_reconsideration(*, restaurant, actor, subject, body):
    with transaction.atomic():
        locked = Restaurant.objects.select_for_update().get(pk=restaurant.pk)
        if locked.status != Status.REJECTED:
            raise ServiceError(
                "NOT_REJECTED", "Reconsideration is only available for rejected registrations.", 409
            )
        open_exists = SupportRequest.objects.filter(
            restaurant=locked,
            category=Category.RECONSIDERATION,
            status__in=[RequestStatus.OPEN, RequestStatus.IN_PROGRESS],
        ).exists()
        if open_exists:
            raise ServiceError("REQUEST_ALREADY_OPEN", "A reconsideration request is already open.", 409)

        request = SupportRequest.objects.create(
            restaurant=locked,
            created_by=actor,
            category=Category.RECONSIDERATION,
            subject=subject.strip(),
            body=body.strip(),
        )
        audit.record(
            action="RECONSIDERATION_SUBMITTED",
            entity_type="support_request",
            entity_id=request.id,
            actor=actor,
            restaurant_id=locked.id,
        )
    return request


def decide_reconsideration(*, request_id, actor, decision, reason, to_status=None):
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("REASON_REQUIRED", "A reason is required for this decision.", 422)

    with transaction.atomic():
        request = (
            SupportRequest.objects.select_for_update()
            .filter(pk=request_id, category=Category.RECONSIDERATION)
            .first()
        )
        if request is None or request.status == RequestStatus.CLOSED:
            raise ServiceError("NOT_FOUND", "Reconsideration request not found.", 404)

        restaurant = Restaurant.objects.get(pk=request.restaurant_id)
        if decision == "APPROVE":
            if to_status not in {Status.PENDING_APPROVAL, Status.ACTIVE}:
                raise ServiceError(
                    "TARGET_STATUS_REQUIRED",
                    "Choose PENDING_APPROVAL or ACTIVE when approving a reconsideration.",
                    422,
                )
            change_status(restaurant_id=restaurant.pk, to_status=to_status, actor=actor, reason=reason)
            request.decision = Decision.APPROVED
        elif decision == "REJECT":
            if restaurant.status != Status.REJECTED:
                raise ServiceError("INVALID_STATUS_TRANSITION", "This restaurant is not rejected.", 409)
            request.decision = Decision.REJECTED
        else:
            raise ServiceError("INVALID_DECISION", "Decision must be APPROVE or REJECT.", 422)

        request.decision_reason = reason
        request.decided_by = actor
        request.decided_at = timezone.now()
        request.status = RequestStatus.CLOSED
        request.save()
        audit.record(
            action="RECONSIDERATION_DECIDED",
            entity_type="support_request",
            entity_id=request.id,
            actor=actor,
            restaurant_id=restaurant.id,
            after={"decision": request.decision},
            reason=reason,
        )
    return request


def update_profile(*, restaurant, actor, changes):
    with transaction.atomic():
        locked = Restaurant.objects.select_for_update().get(pk=restaurant.pk)
        before = {"name": locked.name, "description": locked.description}
        if "name" in changes:
            locked.name = changes["name"].strip()
        if "description" in changes:
            locked.description = changes["description"].strip()
        locked.save(update_fields=["name", "description", "updated_at"])
        audit.record(
            action="RESTAURANT_PROFILE_UPDATED",
            entity_type="restaurant",
            entity_id=locked.id,
            actor=actor,
            restaurant_id=locked.id,
            before=before,
            after={"name": locked.name, "description": locked.description},
        )
    return locked


def update_settings(*, restaurant, actor, changes):
    with transaction.atomic():
        locked = Restaurant.objects.select_for_update().get(pk=restaurant.pk)
        before = {
            "enabled_modes": locked.enabled_modes,
            "accepts_orders": locked.accepts_orders,
            "bill_request_enabled": locked.bill_request_enabled,
        }
        if "enabled_modes" in changes:
            locked.enabled_modes = changes["enabled_modes"]
        if "accepts_orders" in changes:
            locked.accepts_orders = changes["accepts_orders"]
        if "bill_request_enabled" in changes:
            locked.bill_request_enabled = changes["bill_request_enabled"]
        locked.save(update_fields=["enabled_modes", "accepts_orders", "bill_request_enabled", "updated_at"])
        audit.record(
            action="RESTAURANT_SETTINGS_UPDATED",
            entity_type="restaurant",
            entity_id=locked.id,
            actor=actor,
            restaurant_id=locked.id,
            before=before,
            after={
                "enabled_modes": locked.enabled_modes,
                "accepts_orders": locked.accepts_orders,
                "bill_request_enabled": locked.bill_request_enabled,
            },
        )
    return locked


def update_branding(*, restaurant, actor, changes):
    from . import branding as brand

    with transaction.atomic():
        locked = Restaurant.objects.select_for_update().get(pk=restaurant.pk)
        before = brand.merged(locked.branding)
        locked.branding = brand.update(locked.branding, changes)
        locked.save(update_fields=["branding", "updated_at"])
        audit.record(
            action="BRANDING_UPDATED",
            entity_type="restaurant",
            entity_id=locked.id,
            actor=actor,
            restaurant_id=locked.id,
            before=before,
            after=locked.branding,
        )
    return locked
