import uuid

from django.db import models
from django.db.models import Q

from apps.restaurants.models import Restaurant


class Table(models.Model):
    """A physical table. Its number is entered by the customer and checked by the backend (D-002)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="tables")
    number = models.CharField(max_length=10)
    is_active = models.BooleanField(default=True)
    # The code printed for this table. Random, not the table number, so it cannot be guessed (D-002 amended).
    qr_token = models.CharField(max_length=64, null=True, blank=True, unique=True)
    # Set when the owner confirms the table is cleaned after its guests have left (D-047).
    cleaned_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["number"]
        constraints = [
            models.UniqueConstraint(
                fields=["restaurant", "number"],
                condition=Q(is_active=True),
                name="unique_active_table_number",
            ),
        ]


class RestaurantQR(models.Model):
    """The single shared QR code for a restaurant (D-002). Only one row may be active."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="qr_codes")
    token = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["restaurant"],
                condition=Q(is_active=True),
                name="one_active_qr_per_restaurant",
            ),
        ]
