"""Phone code checks (D-013, D-013a, D-014). A check only proves the phone; sessions are in apps.dining."""
import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.delivery import send_code
from apps.core.errors import ServiceError
from apps.restaurants.services import is_accepting_orders
from apps.tables.models import Table

from .models import PhoneVerificationAttempt as Attempt

MAX_SENDS = 3
NO_CHECK = "This check was not found or has ended. Start again."


def _hash(attempt_id, code):
    message = f"{attempt_id}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def _new_code():
    return f"{secrets.randbelow(10**6):06d}"


def cleanup_expired_attempts(limit=100):
    """D-013a: clear phone numbers and code hashes from expired checks. Bounded, runs on access."""
    now = timezone.now()
    ids = list(
        Attempt.objects.filter(expires_at__lt=now)
        .filter(Q(phone__isnull=False) | ~Q(code_hash=""))
        .values_list("id", flat=True)[:limit]
    )
    if ids:
        Attempt.objects.filter(id__in=ids).update(phone=None, code_hash="", status=Attempt.Status.EXPIRED)


def start_check(*, restaurant, phone, mode, table_number="", table_token=""):
    cleanup_expired_attempts()
    if not is_accepting_orders(restaurant):
        raise ServiceError("RESTAURANT_NOT_ACCEPTING_ORDERS", "This restaurant is not taking orders right now.", 403)
    if mode != "dine_in":
        raise ServiceError("MODE_NOT_AVAILABLE", "Only dine-in ordering is available for now.", 422)
    if mode not in restaurant.enabled_modes:
        raise ServiceError("MODE_NOT_AVAILABLE", "This ordering option is not offered by the restaurant.", 422)
    if mode == "delivery":
        raise ServiceError("MODE_NOT_AVAILABLE_YET", "Delivery ordering is not available yet.", 422)

    table = None
    if mode == "dine_in":
        from apps.tables.services import resolve_table_token

        if table_token:
            # The table is known from its code. Guests do not type a table number.
            table = resolve_table_token(table_token, restaurant=restaurant)
            if table is None:
                raise ServiceError("TABLE_NOT_FOUND", "This table code is not valid for this restaurant.", 422)
        else:
            number = (table_number or "").strip().upper()
            if not number:
                raise ServiceError("TABLE_REQUIRED", "Scan the code on your table to order.", 422)
            table = Table.objects.filter(restaurant=restaurant, number=number, is_active=True).first()
            if table is None:
                raise ServiceError("TABLE_NOT_FOUND", "That table number is not valid for this restaurant.", 422)

    now = timezone.now()
    with transaction.atomic():
        attempt = Attempt.objects.create(
            restaurant=restaurant,
            table=table,
            mode=mode,
            phone=phone,
            expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
            last_sent_at=now,
            sends=1,
        )
        code = _new_code()
        attempt.code_hash = _hash(attempt.id, code)
        attempt.save(update_fields=["code_hash"])
        send_code("SMS", phone, code)
    return attempt


def _locked(restaurant, attempt_id):
    attempt = Attempt.objects.select_for_update().filter(pk=attempt_id, restaurant=restaurant).first()
    if attempt is None:
        raise ServiceError("NOT_FOUND", NO_CHECK, 404)
    return attempt


def resend_code(*, restaurant, attempt_id):
    cleanup_expired_attempts()
    now = timezone.now()
    with transaction.atomic():
        attempt = _locked(restaurant, attempt_id)
        if attempt.status != Attempt.Status.PENDING or attempt.expires_at <= now or attempt.phone is None:
            raise ServiceError("CHECK_NOT_ACTIVE", NO_CHECK, 400)
        if attempt.sends >= MAX_SENDS:
            raise ServiceError("RESEND_LIMIT_REACHED", "Too many codes were sent. Start again.", 429)
        if (now - attempt.last_sent_at).total_seconds() < settings.OTP_RESEND_SECONDS:
            raise ServiceError("RESEND_TOO_SOON", "Please wait a minute before requesting another code.", 429)
        code = _new_code()
        attempt.code_hash = _hash(attempt.id, code)
        attempt.sends += 1
        attempt.last_sent_at = now
        attempt.save(update_fields=["code_hash", "sends", "last_sent_at"])
        send_code("SMS", attempt.phone, code)
    return attempt


def verify_code(*, restaurant, attempt_id, code):
    """Check the code. On success returns (attempt, phone) once, then clears the phone (D-013).

    Wrong attempts are saved before the error is raised.
    """
    cleanup_expired_attempts()
    now = timezone.now()
    failed = False
    remaining = 0
    phone = None
    with transaction.atomic():
        attempt = _locked(restaurant, attempt_id)
        if attempt.status == Attempt.Status.LOCKED:
            raise ServiceError("ATTEMPTS_EXCEEDED", "Too many incorrect attempts. Start again.", 423)
        if attempt.status != Attempt.Status.PENDING or attempt.expires_at <= now or attempt.phone is None:
            raise ServiceError("CODE_EXPIRED", "This code has expired. Request a new code.", 400)

        if hmac.compare_digest(_hash(attempt.id, code), attempt.code_hash):
            phone = attempt.phone
            attempt.status = Attempt.Status.VERIFIED
            attempt.verified_at = now
            attempt.phone = None
            attempt.code_hash = ""
            attempt.save(update_fields=["status", "verified_at", "phone", "code_hash"])
        else:
            attempt.attempts += 1
            if attempt.attempts >= settings.OTP_MAX_ATTEMPTS:
                attempt.status = Attempt.Status.LOCKED
            attempt.save(update_fields=["attempts", "status"])
            failed = True
            remaining = max(0, settings.OTP_MAX_ATTEMPTS - attempt.attempts)

    if failed:
        raise ServiceError("CODE_INCORRECT", f"Incorrect code. {remaining} attempts left.", 400)
    return attempt, phone
