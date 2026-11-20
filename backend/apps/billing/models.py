import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.dining.models import DiningSession
from apps.restaurants.models import Restaurant


class Bill(models.Model):
    """One consolidated bill per dining session (D-045 lifecycle, Phase 6).

    Totals are fixed when issued: orders are locked and rejected orders are excluded.
    """

    class Status(models.TextChoices):
        ISSUED = "ISSUED", "Issued"
        PAID = "PAID", "Paid"
        VOID = "VOID", "Void"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="bills")
    session = models.ForeignKey(DiningSession, on_delete=models.PROTECT, related_name="bills")
    total_paise = models.PositiveIntegerField()
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.ISSUED)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    issued_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    void_reason = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["issued_at"]
        constraints = [
            # Only one open bill per session at a time.
            models.UniqueConstraint(fields=["session"], condition=Q(status="ISSUED"), name="one_open_bill_per_session"),
        ]


class Payment(models.Model):
    """A counter payment. Append-only: payments are never edited or deleted."""

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        CARD = "CARD", "Card"
        UPI_COUNTER = "UPI_COUNTER", "UPI (shown at counter)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, related_name="payments")
    amount_paise = models.PositiveIntegerField()
    method = models.CharField(max_length=12, choices=Method.choices)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    recorded_at = models.DateTimeField(auto_now_add=True)


class BillRequest(models.Model):
    """A guest's Request Bill press (D-015): PENDING, PROCESSING, then COMPLETED."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="bill_requests")
    session = models.ForeignKey(DiningSession, on_delete=models.PROTECT, related_name="bill_requests")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    processing_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    handled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["session"], condition=Q(status__in=["PENDING", "PROCESSING"]),
                name="one_open_bill_request_per_session",
            ),
        ]
