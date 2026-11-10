from .models import AuditLog


def record(*, action, entity_type, entity_id, actor=None, restaurant_id=None, before=None, after=None, reason=""):
    actor_role = "PLATFORM_ADMIN" if actor is not None and getattr(actor, "is_platform_admin", False) else ""
    return AuditLog.objects.create(
        actor=actor if actor is not None and actor.is_authenticated else None,
        actor_role=actor_role,
        restaurant_id=restaurant_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        before=before,
        after=after,
        reason=reason or "",
    )
