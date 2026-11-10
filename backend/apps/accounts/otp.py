"""Verification codes: issue, deliver and verify (D-013, D-013b).

Rules: 6-digit code, 5-minute expiry, 5 wrong attempts then locked, one resend
per minute, single use, hashed at rest with a server-side key.
"""
import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core.errors import ServiceError

from .delivery import send_code
from .models import OtpChallenge

NO_CODE_MESSAGE = "No active code was found. Request a new code and try again."


def _code_hash(challenge_id, code):
    message = f"{challenge_id}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def issue_challenge(user, purpose, channel, destination):
    """Create a new code, invalidate older unused codes, and deliver the code."""
    now = timezone.now()
    with transaction.atomic():
        latest = (
            OtpChallenge.objects.select_for_update()
            .filter(user=user, purpose=purpose)
            .order_by("-created_at")
            .first()
        )
        if latest and (now - latest.created_at).total_seconds() < settings.OTP_RESEND_SECONDS:
            raise ServiceError("RESEND_TOO_SOON", "Please wait a minute before requesting another code.", 429)

        OtpChallenge.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(used_at=now)

        code = f"{secrets.randbelow(10**6):06d}"
        challenge = OtpChallenge.objects.create(
            user=user,
            purpose=purpose,
            channel=channel,
            code_hash="",
            expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        )
        challenge.code_hash = _code_hash(challenge.id, code)
        challenge.save(update_fields=["code_hash"])

        # If delivery fails, this raises and the whole transaction rolls back.
        send_code(channel, destination, code)
    return challenge


def verify_challenge(user, purpose, code):
    """Check a code. Wrong attempts are saved before the error is raised."""
    now = timezone.now()
    failed = False
    remaining = 0
    with transaction.atomic():
        challenge = (
            OtpChallenge.objects.select_for_update()
            .filter(user=user, purpose=purpose, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if challenge is None:
            raise ServiceError("CODE_NOT_FOUND", NO_CODE_MESSAGE, 400)
        if challenge.expires_at <= now:
            raise ServiceError("CODE_EXPIRED", "This code has expired. Request a new code.", 400)
        if challenge.attempts >= settings.OTP_MAX_ATTEMPTS:
            raise ServiceError("ATTEMPTS_EXCEEDED", "Too many incorrect attempts. Request a new code.", 423)

        if hmac.compare_digest(_code_hash(challenge.id, code), challenge.code_hash):
            challenge.used_at = now
            challenge.save(update_fields=["used_at"])
        else:
            challenge.attempts += 1
            challenge.save(update_fields=["attempts"])
            failed = True
            remaining = max(0, settings.OTP_MAX_ATTEMPTS - challenge.attempts)

    if failed:
        raise ServiceError("CODE_INCORRECT", f"Incorrect code. {remaining} attempts left.", 400)
    return challenge
