from datetime import timedelta
from unittest.mock import patch

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.restaurants.models import Restaurant, RestaurantMembership

from .delivery import MemorySender
from .models import OtpChallenge, User

PASSWORD = "Sturdy-Passw0rd!"
PHONE = "+919000000001"
EMAIL = "owner1@example.com"
TEST_SENDER = {"OTP_SENDER": "apps.accounts.delivery.MemorySender"}


def last_code(phone_or_email):
    entry = [m for m in MemorySender.sent if m["destination"] == phone_or_email][-1]
    return entry["code"]


@override_settings(**TEST_SENDER)
class RegistrationAndLoginTests(APITestCase):
    def setUp(self):
        MemorySender.sent = []

    def register(self, phone=PHONE, email=EMAIL):
        return self.client.post(
            "/api/v1/auth/register/start/",
            {
                "phone": phone,
                "email": email,
                "password": PASSWORD,
                "restaurant_name": "Test Kitchen",
            },
            format="json",
        )

    def test_registration_creates_pending_restaurant_and_never_returns_codes(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("code", response.content.decode().lower())
        restaurant = Restaurant.objects.get()
        self.assertEqual(restaurant.status, Restaurant.Status.PENDING_APPROVAL)
        self.assertEqual(RestaurantMembership.objects.get().role, RestaurantMembership.Role.OWNER)

    def test_login_is_blocked_until_phone_and_email_are_verified(self):
        self.register()
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": PHONE, "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ACCOUNT_NOT_VERIFIED")

    def test_full_verification_then_login_returns_tokens(self):
        self.register()
        self.client.post("/api/v1/auth/verify-phone/", {"phone": PHONE, "code": last_code(PHONE)}, format="json")
        self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": last_code(EMAIL)}, format="json")
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": PHONE, "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.json())
        self.assertIn("refresh", response.json())

    def test_wrong_password_is_rejected_with_generic_error(self):
        self.register()
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": PHONE, "password": "wrong-password-1"}, format="json"
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "INVALID_CREDENTIALS")

    def test_five_wrong_codes_lock_the_attempt(self):
        self.register()
        for _ in range(5):
            response = self.client.post(
                "/api/v1/auth/verify-phone/", {"phone": PHONE, "code": "000000"}, format="json"
            )
            self.assertEqual(response.json()["error"]["code"], "CODE_INCORRECT")
        response = self.client.post(
            "/api/v1/auth/verify-phone/", {"phone": PHONE, "code": last_code(PHONE)}, format="json"
        )
        self.assertEqual(response.status_code, 423)
        self.assertEqual(response.json()["error"]["code"], "ATTEMPTS_EXCEEDED")

    def test_expired_code_is_rejected(self):
        self.register()
        OtpChallenge.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.client.post(
            "/api/v1/auth/verify-phone/", {"phone": PHONE, "code": last_code(PHONE)}, format="json"
        )
        self.assertEqual(response.json()["error"]["code"], "CODE_EXPIRED")

    def test_code_cannot_be_used_twice(self):
        self.register()
        code = last_code(PHONE)
        first = self.client.post("/api/v1/auth/verify-phone/", {"phone": PHONE, "code": code}, format="json")
        second = self.client.post("/api/v1/auth/verify-phone/", {"phone": PHONE, "code": code}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.json()["error"]["code"], "CODE_NOT_FOUND")

    def test_resend_within_one_minute_is_refused_over_http(self):
        self.register()
        response = self.client.post(
            "/api/v1/auth/register/resend/", {"phone": PHONE, "channel": "SMS"}, format="json"
        )
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"]["code"], "RESEND_TOO_SOON")
        self.assertEqual(len([m for m in MemorySender.sent if m["destination"] == PHONE]), 1)

    def test_resend_after_cooldown_sends_a_new_code(self):
        self.register()
        OtpChallenge.objects.update(created_at=timezone.now() - timedelta(seconds=120))
        response = self.client.post(
            "/api/v1/auth/register/resend/", {"phone": PHONE, "channel": "SMS"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len([m for m in MemorySender.sent if m["destination"] == PHONE]), 2)

    def test_resend_within_one_minute_is_refused_at_service_level(self):
        self.register()
        from apps.accounts.otp import issue_challenge
        from apps.core.errors import ServiceError

        user = User.objects.get(phone=PHONE)
        with self.assertRaises(ServiceError) as ctx:
            issue_challenge(user, OtpChallenge.Purpose.REGISTRATION_PHONE, "SMS", PHONE)
        self.assertEqual(ctx.exception.code, "RESEND_TOO_SOON")

    def test_no_delivery_configured_refuses_registration_and_creates_nothing(self):
        with override_settings(OTP_SENDER="apps.accounts.delivery.DisabledSender"):
            response = self.register()
        self.assertEqual(response.status_code, 503)
        self.assertFalse(User.objects.exists())
        self.assertFalse(Restaurant.objects.exists())

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            "/api/v1/auth/register/start/",
            {"phone": PHONE, "email": EMAIL, "password": "1234567890", "restaurant_name": "X"},
            format="json",
        )
        self.assertEqual(response.status_code, 422)
