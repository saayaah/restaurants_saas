from django.db import transaction

from apps.accounts.models import User
from apps.core import audit
from apps.core.errors import ServiceError

from .models import Organization, Restaurant, RestaurantMembership

MANAGER = RestaurantMembership.Role.BRANCH_MANAGER

BRANCH_EDITABLE_FIELDS = ("name", "description", "city", "state", "pincode", "country")


def create_organization(*, name, owner_phone, actor):
    """Super Admin creates a chain for an existing owner account. The owner must already be registered."""
    owner = User.objects.filter(phone=owner_phone).first()
    if owner is None:
        raise ServiceError("OWNER_NOT_FOUND", "No account uses that phone number. The owner must register first.", 404)
    with transaction.atomic():
        organization = Organization.objects.create(name=name.strip(), owner=owner)
        RestaurantMembership.objects.create(
            user=owner, organization=organization, role=RestaurantMembership.Role.ORG_OWNER
        )
        audit.record(action="ORGANIZATION_CREATED", entity_type="organization", entity_id=organization.id, actor=actor)
    return organization


def update_organization(*, organization, name, actor):
    with transaction.atomic():
        before = {"name": organization.name}
        organization.name = name.strip()
        organization.save(update_fields=["name", "updated_at"])
        audit.record(action="ORGANIZATION_UPDATED", entity_type="organization", entity_id=organization.id,
                     actor=actor, before=before, after={"name": organization.name})
    return organization


def _branch_of(organization, restaurant_id):
    branch = Restaurant.objects.filter(organization=organization, pk=restaurant_id).first()
    if branch is None:
        raise ServiceError("NOT_FOUND", "Branch not found.", 404)
    return branch


def create_branch(*, organization, data, actor):
    """A new branch waits for Super Admin approval, like every other restaurant on the platform."""
    with transaction.atomic():
        branch = Restaurant.objects.create(
            organization=organization,
            name=data["name"].strip(),
            description=data.get("description", "").strip(),
            city=data["city"].strip(),
            state=data["state"],
            pincode=data["pincode"],
            country=data.get("country", "India"),
            status=Restaurant.Status.PENDING_APPROVAL,
            enabled_modes=["dine_in"],
            accepts_orders=True,
        )
        audit.record(action="BRANCH_CREATED", entity_type="restaurant", entity_id=branch.id,
                     actor=actor, restaurant_id=branch.id)
    return branch


def update_branch(*, organization, restaurant_id, data, actor):
    with transaction.atomic():
        branch = _branch_of(organization, restaurant_id)
        before = {key: getattr(branch, key) for key in data}
        for key, value in data.items():
            setattr(branch, key, value.strip() if isinstance(value, str) else value)
        branch.save(update_fields=[*data.keys(), "updated_at"])
        audit.record(action="BRANCH_UPDATED", entity_type="restaurant", entity_id=branch.id, actor=actor,
                     restaurant_id=branch.id, before=before, after={key: getattr(branch, key) for key in data})
    return branch


def set_branch_accepting(*, organization, restaurant_id, accepting, actor):
    """Pausing a branch stops it taking new orders. It does not suspend the branch or change its approval status."""
    with transaction.atomic():
        branch = _branch_of(organization, restaurant_id)
        branch.accepts_orders = accepting
        branch.save(update_fields=["accepts_orders", "updated_at"])
        audit.record(action="BRANCH_ORDERS_ON" if accepting else "BRANCH_ORDERS_OFF", entity_type="restaurant",
                     entity_id=branch.id, actor=actor, restaurant_id=branch.id)
    return branch


def link_branch(*, organization, restaurant_id, actor):
    """Super Admin adds an existing independent restaurant to a chain. A restaurant can belong to one chain only."""
    with transaction.atomic():
        restaurant = Restaurant.objects.select_for_update().filter(pk=restaurant_id).first()
        if restaurant is None:
            raise ServiceError("NOT_FOUND", "Restaurant not found.", 404)
        if restaurant.organization_id == organization.id:
            return restaurant
        if restaurant.organization_id is not None:
            raise ServiceError("ALREADY_IN_ORGANIZATION",
                               "This restaurant already belongs to another organization.", 409)
        restaurant.organization = organization
        restaurant.save(update_fields=["organization", "updated_at"])
        audit.record(action="BRANCH_LINKED", entity_type="restaurant", entity_id=restaurant.id,
                     actor=actor, restaurant_id=restaurant.id)
    return restaurant


def assign_branch_manager(*, organization, phone, restaurant_id, actor):
    """Give a registered account manager access to one branch of the organization."""
    user = User.objects.filter(phone=phone).first()
    if user is None:
        raise ServiceError("USER_NOT_FOUND", "No account uses that phone number. The manager must register first.", 404)
    branch = Restaurant.objects.filter(organization=organization, pk=restaurant_id).first()
    if branch is None:
        raise ServiceError("NOT_FOUND", "Branch not found.", 404)
    with transaction.atomic():
        membership = RestaurantMembership.objects.select_for_update().filter(user=user, restaurant=branch).first()
        created = False
        if membership is None:
            membership = RestaurantMembership.objects.create(user=user, restaurant=branch, role=MANAGER)
            created = True
        elif membership.role != MANAGER:
            raise ServiceError("ROLE_CONFLICT", "This person already has a different role at this branch.", 409)
        else:
            membership.is_active = True
            membership.save(update_fields=["is_active"])
        audit.record(action="BRANCH_MANAGER_ASSIGNED", entity_type="membership", entity_id=membership.id,
                     actor=actor, restaurant_id=branch.id)
    return membership, created


def deactivate_branch_manager(*, organization, membership_id, actor):
    membership = (
        RestaurantMembership.objects.select_related("restaurant")
        .filter(pk=membership_id, role=MANAGER, restaurant__organization=organization)
        .first()
    )
    if membership is None:
        raise ServiceError("NOT_FOUND", "Manager not found.", 404)
    with transaction.atomic():
        membership.is_active = False
        membership.save(update_fields=["is_active"])
        audit.record(action="BRANCH_MANAGER_DEACTIVATED", entity_type="membership", entity_id=membership.id,
                     actor=actor, restaurant_id=membership.restaurant_id)
    return membership
