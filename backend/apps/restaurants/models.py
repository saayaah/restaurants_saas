import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class Organization(models.Model):
    """A chain of branches under one owner account. An independent restaurant has no organization."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="owned_organizations"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Restaurant(models.Model):
    class Status(models.TextChoices):
        PENDING_APPROVAL = "PENDING_APPROVAL", "Pending approval"
        ACTIVE = "ACTIVE", "Active"
        RESTRICTED = "RESTRICTED", "Restricted (unpaid commission)"
        SUSPENDED = "SUSPENDED", "Suspended"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING_APPROVAL)
    accepts_orders = models.BooleanField(default=True)
    # Registration details (from the sign-up form)
    licence_id = models.CharField(max_length=30, unique=True, null=True, blank=True)
    pincode = models.CharField(max_length=6, blank=True, default="")
    city = models.CharField(max_length=80, blank=True, default="")
    state = models.CharField(max_length=60, blank=True, default="")
    country = models.CharField(max_length=40, blank=True, default="India")
    enabled_modes = models.JSONField(default=list, blank=True)
    bill_request_enabled = models.BooleanField(default=False)
    display_sequence_counter = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    rejection_reason = models.TextField(blank=True, default="")
    suspension_reason = models.TextField(blank=True, default="")
    # Look and feel for the guest pages (see branding.py). Colours and simple choices only.
    branding = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Empty for an independent restaurant. Set for each branch of a chain.
    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, null=True, blank=True, related_name="branches"
    )

    def __str__(self):
        return f"Restaurant {self.id}"


class RestaurantMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        KITCHEN = "KITCHEN", "Kitchen"
        ORG_OWNER = "ORG_OWNER", "Organization owner"
        BRANCH_MANAGER = "BRANCH_MANAGER", "Branch manager"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="memberships")
    # Empty for an organization owner, who reaches every branch of the organization.
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.PROTECT, related_name="memberships", null=True, blank=True
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, null=True, blank=True, related_name="memberships"
    )
    role = models.CharField(max_length=16, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "restaurant"], name="unique_membership_per_restaurant"),
            # A restaurant has exactly one owner account in V1.
            models.UniqueConstraint(
                fields=["restaurant"], condition=Q(role="OWNER"), name="one_owner_per_restaurant"
            ),
            # One organization owner per organization.
            models.UniqueConstraint(
                fields=["organization"], condition=Q(role="ORG_OWNER"), name="one_org_owner_per_organization"
            ),
            # Organization owners attach to an organization only; every other role attaches to a branch.
            models.CheckConstraint(
                condition=(
                    Q(role="ORG_OWNER", restaurant__isnull=True, organization__isnull=False)
                    | (~Q(role="ORG_OWNER") & Q(restaurant__isnull=False))
                ),
                name="membership_role_scope",
            ),
        ]


class RestaurantStatusHistory(models.Model):
    """Append-only record of every status decision (D-011)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="status_history")
    from_status = models.CharField(max_length=20)
    to_status = models.CharField(max_length=20)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    reason = models.TextField(blank=True, default="")
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at"]


class SupportRequest(models.Model):
    class Category(models.TextChoices):
        RECONSIDERATION = "RECONSIDERATION", "Reconsideration of rejected registration"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        CLOSED = "CLOSED", "Closed"

    class Decision(models.TextChoices):
        NONE = "NONE", "No decision"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="support_requests")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    category = models.CharField(max_length=24, choices=Category.choices)
    subject = models.CharField(max_length=200)
    body = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    decision = models.CharField(max_length=10, choices=Decision.choices, default=Decision.NONE)
    decision_reason = models.TextField(blank=True, default="")
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
