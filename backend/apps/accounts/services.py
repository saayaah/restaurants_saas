from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.errors import ServiceError

from .models import OtpChallenge, User
from .otp import NO_CODE_MESSAGE, issue_challenge, verify_challenge

PURPOSE_PHONE = OtpChallenge.Purpose.REGISTRATION_PHONE
PURPOSE_EMAIL = OtpChallenge.Purpose.REGISTRATION_EMAIL


def check_password(password, user):
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise ServiceError("WEAK_PASSWORD", " ".join(exc.messages), 422)


def resend_code(*, phone, channel):
    """Send a new code to an unverified account. Responses never reveal whether the account exists."""
    user = User.objects.filter(phone=phone, phone_verified_at__isnull=True).first()
    if user is None:
        return
    if channel == "SMS":
        issue_challenge(user, PURPOSE_PHONE, "SMS", phone)
        return
    if user.email and user.email_verified_at is None:
        issue_challenge(user, PURPOSE_EMAIL, "EMAIL", user.email)


def verify_phone(*, phone, code, password=""):
    user = User.objects.filter(phone=phone).first()
    if user is None:
        raise ServiceError("CODE_NOT_FOUND", NO_CODE_MESSAGE, 400)

    # Staff accounts are created without a password and choose one here.
    needs_password = not user.has_usable_password()
    if needs_password:
        if not password:
            raise ServiceError("PASSWORD_REQUIRED", "Choose a password to finish setting up your account.", 422)
        check_password(password, user)

    verify_challenge(user, PURPOSE_PHONE, code)
    with transaction.atomic():
        if needs_password:
            user.set_password(password)
        user.phone_verified_at = timezone.now()
        user.save(update_fields=["password", "phone_verified_at", "updated_at"])
    return user


def verify_email(*, email, code):
    user = User.objects.filter(email=email.strip().lower()).first()
    if user is None:
        raise ServiceError("CODE_NOT_FOUND", NO_CODE_MESSAGE, 400)
    verify_challenge(user, PURPOSE_EMAIL, code)
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at", "updated_at"])
    return user


def can_log_in(user):
    """Verified phone is always required. Verified email is required when the account has one."""
    if user.phone_verified_at is None:
        return False
    if user.email and user.email_verified_at is None:
        return False
    return True
