from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.delivery import MemorySender
from apps.accounts.models import User
from apps.restaurants.models import Restaurant

PASSWORD = "Sturdy-Passw0rd!"
PHONE = "+919000001801"
EMAIL = "signup-owner@example.com"


def details(**overrides):
    data = {
        "owner_name": "Test Owner", "phone": PHONE, "email": EMAIL,
        "password": PASSWORD, "confirm_password": PASSWORD,
        "restaurant_name": "Test Kitchen", "licence_id": "LIC-SIGNUP-0001",
        "pincode": "575001", "city": "Mangaluru", "state": "Karnataka", "country": "India",
    }
    data.update(overrides)
    return data


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender", REGISTRATION_PHONE_CODE_REQUIRED=False)
class SignupFlowTests(APITestCase):
    def setUp(self):
        MemorySender.sent = []

    def email_code(self):
        return [m["code"] for m in MemorySender.sent if m["destination"] == EMAIL][-1]

    def test_email_code_is_sent_before_the_details_are_entered(self):
        response = self.client.post("/api/v1/auth/signup/email-code/", {"email": EMAIL, "phone": PHONE}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(len([m for m in MemorySender.sent if m["destination"] == EMAIL]), 1)

    def test_verified_email_then_details_creates_the_account_and_restaurant(self):
        self.client.post("/api/v1/auth/signup/email-code/", {"email": EMAIL, "phone": PHONE}, format="json")
        verified = self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": self.email_code()}, format="json")
        self.assertEqual(verified.status_code, 200, verified.content)
        response = self.client.post("/api/v1/auth/register/start/", details(), format="json")
        self.assertEqual(response.status_code, 201, response.content)
        user = User.objects.get(phone=PHONE)
        self.assertTrue(user.is_active)
        self.assertEqual(user.full_name, "Test Owner")
        self.assertEqual(Restaurant.objects.get().state, "Karnataka")
        login = self.client.post("/api/v1/auth/login/", {"phone": PHONE, "password": PASSWORD}, format="json")
        self.assertEqual(login.status_code, 200, login.content)

    def test_details_are_refused_while_the_email_is_not_verified(self):
        self.client.post("/api/v1/auth/signup/email-code/", {"email": EMAIL, "phone": PHONE}, format="json")
        response = self.client.post("/api/v1/auth/register/start/", details(), format="json")
        self.assertEqual(response.status_code, 409)
        self.assertFalse(Restaurant.objects.exists())

    def test_phone_code_says_it_is_not_available_yet(self):
        response = self.client.post("/api/v1/auth/signup/phone-code/", {"phone": PHONE}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "SMS_NOT_CONNECTED")

    def test_public_settings_say_the_phone_code_is_off(self):
        response = self.client.get("/api/v1/public/config/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["phone_verification_required"])

    def test_password_needs_a_letter_a_number_and_a_symbol(self):
        self.client.post("/api/v1/auth/signup/email-code/", {"email": EMAIL, "phone": PHONE}, format="json")
        self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": self.email_code()}, format="json")
        for weak in ["abcdefghij", "12345678!", "Passw0rd"]:
            response = self.client.post("/api/v1/auth/register/start/",
                                        details(password=weak, confirm_password=weak), format="json")
            self.assertEqual(response.json()["error"]["code"], "WEAK_PASSWORD", weak)

    def test_eight_characters_with_letter_number_and_symbol_is_accepted(self):
        self.client.post("/api/v1/auth/signup/email-code/", {"email": EMAIL, "phone": PHONE}, format="json")
        self.client.post("/api/v1/auth/verify-email/", {"email": EMAIL, "code": self.email_code()}, format="json")
        response = self.client.post("/api/v1/auth/register/start/",
                                    details(password="Abcd1234!", confirm_password="Abcd1234!"), format="json")
        self.assertEqual(response.status_code, 201, response.content)
