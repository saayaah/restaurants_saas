import secrets

from django.db import transaction

from apps.core import audit
from apps.core.errors import ServiceError
from apps.restaurants.models import Restaurant

from .models import RestaurantQR, Table


def normalise_table_number(number):
    return number.strip().upper()


def ensure_table_number_free(*, restaurant, number, exclude_pk=None):
    clashes = Table.objects.filter(restaurant=restaurant, number=number, is_active=True)
    if exclude_pk is not None:
        clashes = clashes.exclude(pk=exclude_pk)
    if clashes.exists():
        raise ServiceError("DUPLICATE_TABLE_NUMBER", "Another active table already uses this number.", 409)


def resolve_token(token):
    """Return the active QR row for a public token, or None. Old tokens stop working on regeneration."""
    if not token:
        return None
    return RestaurantQR.objects.select_related("restaurant").filter(token=token, is_active=True).first()


def ensure_active_qr(*, restaurant):
    with transaction.atomic():
        locked = Restaurant.objects.select_for_update().get(pk=restaurant.pk)
        qr = RestaurantQR.objects.filter(restaurant=locked, is_active=True).first()
        if qr is None:
            qr = RestaurantQR.objects.create(restaurant=locked, token=secrets.token_urlsafe(24))
            audit.record(
                action="QR_CREATED", entity_type="qr", entity_id=qr.id, restaurant_id=locked.id
            )
    return qr


def regenerate_qr(*, restaurant, actor):
    with transaction.atomic():
        locked = Restaurant.objects.select_for_update().get(pk=restaurant.pk)
        old = RestaurantQR.objects.filter(restaurant=locked, is_active=True).first()
        if old is not None:
            RestaurantQR.objects.filter(pk=old.pk).update(is_active=False)
        qr = RestaurantQR.objects.create(restaurant=locked, token=secrets.token_urlsafe(24))
        audit.record(
            action="QR_REGENERATED",
            entity_type="qr",
            entity_id=qr.id,
            actor=actor,
            restaurant_id=locked.id,
            before={"previous_qr_id": str(old.id) if old else None},
            after={"qr_id": str(qr.id)},
        )
    return qr


def ensure_table_token(*, table, actor=None, regenerate=False):
    """Give a table its own code. Regenerating replaces the old code at once."""
    from django.db import transaction as tx

    with tx.atomic():
        locked = Table.objects.select_for_update().get(pk=table.pk)
        if locked.qr_token and not regenerate:
            return locked
        old = locked.qr_token
        locked.qr_token = secrets.token_urlsafe(24)
        locked.save(update_fields=["qr_token", "updated_at"])
        audit.record(action="TABLE_QR_REGENERATED" if old else "TABLE_QR_CREATED", entity_type="table",
                     entity_id=locked.id, actor=actor, restaurant_id=locked.restaurant_id)
    return locked


def resolve_table_token(token, restaurant=None):
    """The active table for a table code, or None. A code from another restaurant never matches."""
    if not token:
        return None
    qs = Table.objects.select_related("restaurant").filter(qr_token=token, is_active=True)
    if restaurant is not None:
        qs = qs.filter(restaurant=restaurant)
    return qs.first()
