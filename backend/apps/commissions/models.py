"""Commission ledger and settlement records (D-016, D-018, D-021, Phase 7).

The ledger is append-only. A completed order creates exactly one COMMISSION entry.
Corrections are new ADJUSTMENT rows made by the Super Admin, never edits or deletes.
"""
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.ordering.models import Order
from apps.restaurants.models import Restaurant


class LedgerEntry(models.Model):
    class EntryType(models.TextChoices):
        COMMISSION = "COMMISSION", "Commission for a completed order"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment by Super Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="ledger_entries")
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.PROTECT, related_name="ledger_entries")
    entry_type = models.CharField(max_length=12, choices=EntryType.choices)
    amount_paise = models.IntegerField()
    reason = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["order"], condition=Q(entry_type="COMMISSION"),
                                    name="one_commission_per_order"),
        ]


class Statement(models.Model):
    """Weekly commission statement, Monday to Sunday. The amount is fixed when issued."""

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open (unpaid)"
        PAID = "PAID", "Paid (verified)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="statements")
    period_start = models.DateField()
    period_end = models.DateField()
    order_count = models.PositiveIntegerField()
    amount_paise = models.IntegerField()
    issued_at = models.DateTimeField()
    due_at = models.DateTimeField()
    status = models.CharField(max_length=6, choices=Status.choices, default=Status.OPEN)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-period_start"]
        constraints = [
            models.UniqueConstraint(fields=["restaurant", "period_start"], name="one_statement_per_week"),
        ]


class SettlementPayment(models.Model):
    """A UPI reference the restaurant submits for a statement. Verified by the Super Admin only."""

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Waiting for check"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    statement = models.ForeignKey(Statement, on_delete=models.PROTECT, related_name="payments")
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="settlement_payments")
    reference = models.CharField(max_length=40, unique=True)   # globally unique: one reference, one use
    amount_paise = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUBMITTED)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["submitted_at"]
        constraints = [
            models.UniqueConstraint(fields=["statement"], condition=Q(status="SUBMITTED"),
                                    name="one_pending_payment_per_statement"),
        ]
