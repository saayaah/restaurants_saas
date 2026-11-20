"""Accounts: users, verification codes and administrative phone-access logs.

Owners, kitchen staff and platform administrators are Users. Customers are never
Users (D-008, D-013). The phone number is the login identity (D-013b).
"""
import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+[1-9]\d{7,14}$",
    message="Enter the phone number in international format, for example +919876543210.",
)


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, phone, password, **extra_fields):
        if not phone:
            raise ValueError("A phone number is required.")
        if not password:
            raise ValueError("A password is required.")
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone = models.CharField(max_length=16, unique=True, validators=[phone_validator])
    phone_verified_at = models.DateTimeField(null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    full_name = models.CharField(max_length=120, blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_platform_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        # Deliberately not the phone number: logs and admin output must not expose it.
        return f"User {self.id}"


class OtpChallenge(models.Model):
    """A verification code. Only a keyed hash of the code is stored (D-013)."""

    class Purpose(models.TextChoices):
        REGISTRATION_PHONE = "REGISTRATION_PHONE", "Registration phone"
        REGISTRATION_EMAIL = "REGISTRATION_EMAIL", "Registration email"
        PASSWORD_RESET = "PASSWORD_RESET", "Password reset"

    class Channel(models.TextChoices):
        SMS = "SMS", "SMS"
        EMAIL = "EMAIL", "Email"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="otp_challenges")
    purpose = models.CharField(max_length=32, choices=Purpose.choices)
    channel = models.CharField(max_length=8, choices=Channel.choices)
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "purpose", "created_at"])]


class PhoneAccessLog(models.Model):
    """Append-only record of every time a full owner phone number is shown (D-011b)."""

    class Screen(models.TextChoices):
        REGISTRATION_REVIEW = "REGISTRATION_REVIEW", "Registration review"
        RECONSIDERATION_REVIEW = "RECONSIDERATION_REVIEW", "Reconsideration review"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    administrator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    owner_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.PROTECT, related_name="+")
    screen = models.CharField(max_length=32, choices=Screen.choices)
    accessed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["accessed_at"]
