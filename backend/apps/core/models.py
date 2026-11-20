import uuid

from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Append-only record of every administrative and security-relevant action (D-018, D-019).

    Database triggers that block UPDATE and DELETE are added in Phase 8.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    actor_role = models.CharField(max_length=20, blank=True, default="")
    restaurant_id = models.UUIDField(null=True, blank=True, db_index=True)
    action = models.CharField(max_length=60)
    entity_type = models.CharField(max_length=40)
    entity_id = models.CharField(max_length=64)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class StoredImage(models.Model):
    """A logo, background or dish photo. Stored in the database, resized and re-saved (metadata removed)."""

    class Kind(models.TextChoices):
        LOGO = "LOGO", "Logo"
        BACKGROUND = "BACKGROUND", "Background"
        ITEM = "ITEM", "Dish photo"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.PROTECT, related_name="images")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    content_type = models.CharField(max_length=40)
    data = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)
