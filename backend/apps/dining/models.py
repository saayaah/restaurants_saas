import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.restaurants.models import Restaurant
from apps.tables.models import Table


class DiningSession(models.Model):
    """One guest's visit (D-041, D-042, D-045).

    A table can have several ACTIVE sessions at once, one per verified phone identity.
    Self-service sessions have no table; they are unique per identity within the restaurant.
    The raw phone number and raw session token are never stored. Only an HMAC of the phone
    (identity_hmac) and a SHA-256 of the token (session_token_hash) are kept, and both are
    cleared when the session completes or expires (D-028, D-043, D-045).
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="dining_sessions")
    table = models.ForeignKey(Table, null=True, blank=True, on_delete=models.PROTECT, related_name="dining_sessions")
    identity_hmac = models.CharField(max_length=64, null=True, blank=True)
    session_token_hash = models.CharField(max_length=64, null=True, blank=True, unique=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    opened_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)
    expired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["opened_at"]
        constraints = [
            # One ACTIVE session per guest per table (D-041). Different guests may share a table.
            models.UniqueConstraint(
                fields=["restaurant", "table", "identity_hmac"],
                condition=Q(status="ACTIVE", table__isnull=False),
                name="one_active_session_per_guest_per_table",
            ),
            # One ACTIVE self-service session per guest per restaurant (D-032, D-051).
            models.UniqueConstraint(
                fields=["restaurant", "identity_hmac"],
                condition=Q(status="ACTIVE", table__isnull=True),
                name="one_active_self_service_session_per_guest",
            ),
        ]
