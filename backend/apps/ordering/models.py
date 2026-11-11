import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.dining.models import DiningSession
from apps.menu.models import MenuItem, ModifierOption
from apps.restaurants.models import Restaurant
from apps.tables.models import Table


class Order(models.Model):
    """A customer order. The UUID is server-generated (D-017). Prices are stored as snapshots."""

    class Status(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        PREPARING = "PREPARING", "Preparing"
        READY = "READY", "Ready"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"

    class Mode(models.TextChoices):
        DINE_IN = "dine_in", "Dine-in"
        SELF_SERVICE = "self_service", "Self-service"
        DELIVERY = "delivery", "Delivery"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="orders")
    # Every order belongs to a dining session (D-027 superseded, D-032 confirmed).
    dining_session = models.ForeignKey(DiningSession, on_delete=models.PROTECT, related_name="orders")
    table = models.ForeignKey(Table, null=True, blank=True, on_delete=models.PROTECT, related_name="orders")
    mode = models.CharField(max_length=20, choices=Mode.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RECEIVED)
    display_number = models.PositiveIntegerField()
    subtotal_paise = models.PositiveIntegerField()
    total_paise = models.PositiveIntegerField()
    # Client-generated key. A repeat submission with the same key creates nothing (D-048).
    idempotency_key = models.CharField(max_length=64, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["restaurant", "display_number"], name="unique_display_number_per_restaurant"),
            models.CheckConstraint(check=Q(total_paise__gt=0), name="order_total_positive"),
            models.UniqueConstraint(
                fields=["dining_session", "idempotency_key"],
                condition=Q(idempotency_key__isnull=False),
                name="unique_idempotency_key_per_session",
            ),
        ]


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="items")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name="order_items")
    name_snapshot = models.CharField(max_length=120)
    unit_price_paise = models.PositiveIntegerField()
    quantity = models.PositiveSmallIntegerField()
    line_total_paise = models.PositiveIntegerField()
    notes = models.CharField(max_length=200, blank=True, default="")


class OrderItemModifier(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_item = models.ForeignKey(OrderItem, on_delete=models.PROTECT, related_name="modifiers")
    option = models.ForeignKey(ModifierOption, on_delete=models.PROTECT, related_name="order_modifiers")
    name_snapshot = models.CharField(max_length=80)
    price_paise = models.PositiveIntegerField(default=0)


class OrderStatusHistory(models.Model):
    """Every status change with its time and responsible user (Phase 5 adds the transitions)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="status_history")
    from_status = models.CharField(max_length=12, blank=True, default="")
    to_status = models.CharField(max_length=12)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    actor_role = models.CharField(max_length=20, blank=True, default="SYSTEM")
    # Required for rejection (D-022). Kept for administrative reference.
    reason = models.TextField(blank=True, default="")
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at"]
