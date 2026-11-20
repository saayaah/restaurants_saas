import json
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
                "password": PASSWORD, "confirm_password": PASSWORD,
                "restaurant_name": "Test Kitchen", "owner_name": "Test Owner", "licence_id": "LIC-TEST-0001", "pincode": "575001", "city": "Mangaluru", "state": "Karnataka",
            },
            format="json",
        )

    def test_registration_creates_pending_restaurant_and_never_returns_codes(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotRegex(response.content.decode(), r"\d{6}")
        restaurant = Restaurant.objects.get()
        self.assertEqual(restaurant.status, Restaurant.Status.PENDING_APPROVAL)
        self.assertEqual(RestaurantMembership.objects.get().role, RestaurantMembership.Role.OWNER)

    @override_settings(REGISTRATION_PHONE_CODE_REQUIRED=True)
    def test_registration_sends_an_sms_code_and_an_email_code(self):
        self.register()
        destinations = sorted(m["destination"] for m in MemorySender.sent)
        self.assertEqual(destinations, sorted([EMAIL, PHONE]))

    def test_login_is_blocked_until_the_email_is_verified(self):
        self.register()
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": PHONE, "password": PASSWORD, "confirm_password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ACCOUNT_NOT_VERIFIED")

    @override_settings(REGISTRATION_PHONE_CODE_REQUIRED=True)
    def test_both_codes_then_login_works(self):
        self.register()
        phone_code = [m["code"] for m in MemorySender.sent if m["destination"] == PHONE][-1]
        phone_ok = self.client.post("/api/v1/auth/verify-phone/", {"phone": PHONE, "code": phone_code}, format="json")
        self.assertEqual(phone_ok.status_code, 200, phone_ok.content)
        email_ok = self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": last_code(EMAIL)}, format="json")
        self.assertEqual(email_ok.status_code, 200, email_ok.content)
        response = self.client.post("/api/v1/auth/login/", {"phone": PHONE, "password": PASSWORD, "confirm_password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIn("access", response.json())

    @override_settings(REGISTRATION_PHONE_CODE_REQUIRED=True)
    def test_email_alone_is_not_enough_to_sign_in(self):
        self.register()
        self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": last_code(EMAIL)}, format="json")
        response = self.client.post("/api/v1/auth/login/", {"phone": PHONE, "password": PASSWORD, "confirm_password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["code"], "ACCOUNT_NOT_VERIFIED")

    def test_wrong_password_is_rejected_with_generic_error(self):
        self.register()
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": PHONE, "password": "wrong-password-1", "confirm_password": "wrong-password-1"}, format="json"
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "INVALID_CREDENTIALS")

    def test_five_wrong_codes_lock_the_attempt(self):
        self.register()
        for _ in range(5):
            response = self.client.post(
                "/api/v1/auth/verify-email/", {"email": EMAIL, "code": "000000"}, format="json"
            )
            self.assertEqual(response.json()["error"]["code"], "CODE_INCORRECT")
        response = self.client.post(
            "/api/v1/auth/verify-email/", {"email": EMAIL, "code": last_code(EMAIL)}, format="json"
        )
        self.assertEqual(response.status_code, 423)
        self.assertEqual(response.json()["error"]["code"], "ATTEMPTS_EXCEEDED")

    def test_expired_code_is_rejected(self):
        self.register()
        OtpChallenge.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.client.post(
            "/api/v1/auth/verify-email/", {"email": EMAIL, "code": last_code(EMAIL)}, format="json"
        )
        self.assertEqual(response.json()["error"]["code"], "CODE_EXPIRED")

    def test_code_cannot_be_used_twice(self):
        self.register()
        code = last_code(EMAIL)
        first = self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": code}, format="json")
        second = self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": code}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.json()["error"]["code"], "CODE_NOT_FOUND")

    def test_resend_within_one_minute_is_refused_over_http(self):
        self.register()
        response = self.client.post(
            "/api/v1/auth/register/resend/", {"phone": PHONE, "channel": "EMAIL"}, format="json"
        )
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"]["code"], "RESEND_TOO_SOON")
        self.assertEqual(len([m for m in MemorySender.sent if m["destination"] == EMAIL]), 1)

    def test_resend_after_cooldown_sends_a_new_email_code(self):
        self.register()
        OtpChallenge.objects.update(created_at=timezone.now() - timedelta(seconds=120))
        response = self.client.post(
            "/api/v1/auth/register/resend/", {"phone": PHONE, "channel": "EMAIL"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len([m for m in MemorySender.sent if m["destination"] == EMAIL]), 2)

    def test_resend_within_one_minute_is_refused_at_service_level(self):
        self.register()
        from apps.accounts.otp import issue_challenge
        from apps.core.errors import ServiceError

        user = User.objects.get(phone=PHONE)
        with self.assertRaises(ServiceError) as ctx:
            issue_challenge(user, OtpChallenge.Purpose.REGISTRATION_EMAIL, "EMAIL", EMAIL)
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
            {"phone": PHONE, "email": EMAIL, "password": "1234567890", "confirm_password": "1234567890", "restaurant_name": "X", "owner_name": "Test Owner", "licence_id": "LIC-TEST-0001", "pincode": "575001", "city": "Mangaluru", "state": "Karnataka"},
            format="json",
        )
        self.assertEqual(response.status_code, 422)


class LoginProtectionTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.user = User.objects.create_user(phone="+919000000601", password="Sturdy-Passw0rd!")
        self.user.phone_verified_at = timezone.now()
        self.user.save()

    def login(self, password, phone="+919000000601"):
        return self.client.post("/api/v1/auth/login/", {"phone": phone, "password": password}, format="json")

    def test_five_wrong_passwords_lock_the_account_even_for_the_right_password(self):
        for _ in range(5):
            self.assertEqual(self.login("wrong-password-1").status_code, 401)
        locked = self.login("Sturdy-Passw0rd!")
        self.assertEqual(locked.status_code, 429)
        self.assertEqual(locked.json()["error"]["code"], "LOGIN_LOCKED")

    def test_a_successful_login_clears_the_failure_count(self):
        for _ in range(3):
            self.login("wrong-password-1")
        self.assertEqual(self.login("Sturdy-Passw0rd!").status_code, 200)
        for _ in range(3):
            self.login("wrong-password-1")
        self.assertEqual(self.login("Sturdy-Passw0rd!").status_code, 200)

    @override_settings(LOGIN_MAX_FAILURES_PER_IP=3, LOGIN_MAX_FAILURES_PER_PHONE=100)
    def test_many_attempts_from_one_address_lock_that_address(self):
        for n in range(3):
            self.login("wrong-password-1", phone=f"+91900000070{n}")
        response = self.login("Sturdy-Passw0rd!")
        self.assertEqual(response.status_code, 429)

    def test_locked_message_does_not_reveal_whether_the_account_exists(self):
        for _ in range(5):
            self.login("wrong-password-1", phone="+919999999999")
        response = self.login("anything", phone="+919999999999")
        self.assertEqual(response.json()["error"]["code"], "LOGIN_LOCKED")


class EmailProviderTests(APITestCase):
    """The email sender, with the network mocked. No real email is sent by these tests."""

    @override_settings(EMAIL_API_KEY="", EMAIL_FROM="")
    def test_missing_key_refuses_with_a_clear_error_and_sends_nothing(self):
        from apps.core.errors import ServiceError
        from .delivery import BrevoEmailSender

        with self.assertRaises(ServiceError) as ctx:
            BrevoEmailSender().send("EMAIL", EMAIL, "123456")
        self.assertEqual(ctx.exception.code, "DELIVERY_NOT_CONFIGURED")

    @override_settings(EMAIL_API_KEY="test-key-not-real", EMAIL_FROM="sender@example.com")
    def test_sends_the_code_with_the_key_in_the_header_only(self):
        from unittest.mock import MagicMock

        from .delivery import BrevoEmailSender

        fake_response = MagicMock()
        fake_response.read.return_value = b"{}"
        with patch("apps.accounts.delivery.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value = fake_response
            BrevoEmailSender().send("EMAIL", EMAIL, "654321")
        request = urlopen.call_args[0][0]
        self.assertEqual(request.get_header("Api-key"), "test-key-not-real")
        body = request.data.decode()
        self.assertIn("654321", body)
        self.assertIn(EMAIL, body)
        self.assertNotIn("test-key-not-real", body)

    @override_settings(EMAIL_API_KEY="test-key-not-real", EMAIL_FROM="sender@example.com")
    def test_provider_failure_does_not_reveal_the_key_or_the_code(self):
        import urllib.error

        from apps.core.errors import ServiceError
        from .delivery import BrevoEmailSender

        error = urllib.error.HTTPError(BrevoEmailSender.URL, 401, "Unauthorized", {}, None)
        with patch("apps.accounts.delivery.urllib.request.urlopen", side_effect=error):
            with self.assertRaises(ServiceError) as ctx:
                BrevoEmailSender().send("EMAIL", EMAIL, "111222")
        self.assertEqual(ctx.exception.code, "DELIVERY_FAILED")
        self.assertNotIn("111222", str(ctx.exception))
        self.assertNotIn("test-key-not-real", str(ctx.exception))

    @override_settings(EMAIL_API_KEY="test-key-not-real", EMAIL_FROM="sender@example.com", SMS_SENDER="apps.accounts.delivery.DisabledSender")
    def test_router_sends_email_to_the_provider_and_refuses_sms_until_configured(self):
        from apps.core.errors import ServiceError
        from .delivery import ProviderSender

        with patch("apps.accounts.delivery.BrevoEmailSender.send") as brevo:
            ProviderSender().send("EMAIL", EMAIL, "999000")
            brevo.assert_called_once()
        with self.assertRaises(ServiceError) as ctx:
            ProviderSender().send("SMS", PHONE, "999000")
        self.assertEqual(ctx.exception.code, "DELIVERY_NOT_CONFIGURED")
