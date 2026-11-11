import uuid

from django.db import models

from apps.restaurants.models import Restaurant
from apps.tables.models import Table


class PhoneVerificationAttempt(models.Model):
    """A phone code check that opens or restores a dining session (D-013, D-013a, D-014, D-046).

    The phone number and code hash are cleared when the check succeeds or expires.
    Only non-personal metadata is kept after that.
    """

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        LOCKED = "LOCKED", "Locked after wrong attempts"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="verification_attempts")
    table = models.ForeignKey(Table, null=True, blank=True, on_delete=models.PROTECT, related_name="verification_attempts")
    mode = models.CharField(max_length=20)
    phone = models.CharField(max_length=16, null=True, blank=True)
    code_hash = models.CharField(max_length=64, blank=True, default="")
    attempts = models.PositiveSmallIntegerField(default=0)
    sends = models.PositiveSmallIntegerField(default=0)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
