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
    """At least 8 characters, with a letter, a number and a symbol; not a common or all-numeric password."""
    import re

    from django.contrib.auth.password_validation import CommonPasswordValidator, NumericPasswordValidator

    if (len(password) < 8 or not re.search(r"[A-Za-z]", password)
            or not re.search(r"\d", password) or not re.search(r"[^A-Za-z0-9]", password)):
        raise ServiceError("WEAK_PASSWORD", "Use at least 8 characters with a mix of letters, numbers and a symbol.", 422)
    for validator in (CommonPasswordValidator(), NumericPasswordValidator()):
        try:
            validator.validate(password, user=user)
        except DjangoValidationError as exc:
            raise ServiceError("WEAK_PASSWORD", " ".join(exc.messages), 422)


def start_signup_email(*, email, phone):
    """Step 1 of the sign-up page: send the email code before the details are entered.

    Creates an inactive, unverified owner record that holds the email and phone until the details are submitted.
    """
    from django.db.models import Q

    from .models import OtpChallenge as Challenge

    email = email.strip().lower()
    if User.objects.filter(is_active=True).filter(Q(email=email) | Q(phone=phone)).exists():
        raise ServiceError("ACCOUNT_EXISTS", "An account already uses this email or phone number. Sign in instead.", 409)
    with transaction.atomic():
        user = User.objects.filter(phone=phone, is_active=False).first()
        if user is None:
            user = User(phone=phone, is_active=False)
            user.set_unusable_password()
        user.email = email
        user.save()
        issue_challenge(user, Challenge.Purpose.REGISTRATION_EMAIL, "EMAIL", email)
    return user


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
    """The verified email is always required. When the phone code is switched on (REGISTRATION_PHONE_CODE_REQUIRED),
    the verified phone is required too. At launch the switch is off."""
    if user.email and user.email_verified_at is None:
        return False
    from django.conf import settings as django_settings

    if getattr(django_settings, "REGISTRATION_PHONE_CODE_REQUIRED", False) and user.phone_verified_at is None:
        return False
    return True


def request_password_reset(*, email):
    """Send a reset code to the account's email. Always answers the same way (no account hints)."""
    from .models import OtpChallenge
    from .otp import issue_challenge

    user = User.objects.filter(email=email.strip().lower()).first()
    if user is None:
        return
    try:
        issue_challenge(user, OtpChallenge.Purpose.PASSWORD_RESET, "EMAIL", user.email)
    except ServiceError:
        # Cooldown or sender trouble: answer exactly as for success. The provider reason is logged.
        return


def reset_password(*, email, code, new_password):
    from .models import OtpChallenge
    from .otp import verify_challenge

    user = User.objects.filter(email=email.strip().lower()).first()
    if user is None:
        raise ServiceError("CODE_NOT_FOUND", NO_CODE_MESSAGE, 400)
    # Check the new password first, so a weak password does not use up the code.
    check_password(new_password, user)
    verify_challenge(user, OtpChallenge.Purpose.PASSWORD_RESET, code)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    from . import throttle
    throttle.clear(phone=user.phone)
    return user
