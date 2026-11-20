from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from apps.accounts.delivery import MemorySender
from apps.accounts.models import User
from apps.customers.models import PhoneVerificationAttempt
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.models import Table
from apps.tables.services import ensure_table_token, resolve_table_token

PHONE = "+919000001401"


class TableCodeTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Dine", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.other = Restaurant.objects.create(name="Other", status="ACTIVE", accepts_orders=True,
                                               enabled_modes=["dine_in"])
        self.owner = User.objects.create_user(phone="+919000001402", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.owner, restaurant=self.restaurant, role="OWNER")
        self.api = APIClient()
        self.api.force_authenticate(self.owner)
        self.table = Table.objects.create(restaurant=self.restaurant, number="2")

    def test_owner_gets_a_code_for_the_table_and_it_stays_the_same(self):
        first = self.api.post(f"/api/v1/restaurant/tables/{self.table.id}/qr/", {}, format="json").json()
        second = self.api.post(f"/api/v1/restaurant/tables/{self.table.id}/qr/", {}, format="json").json()
        self.assertTrue(first["qr_token"])
        self.assertEqual(first["qr_token"], second["qr_token"])

    def test_regenerating_stops_the_old_code_at_once(self):
        old = ensure_table_token(table=self.table).qr_token
        new = self.api.post(f"/api/v1/restaurant/tables/{self.table.id}/qr/", {"regenerate": True},
                            format="json").json()["qr_token"]
        self.assertNotEqual(old, new)
        self.assertIsNone(resolve_table_token(old))
        self.assertIsNotNone(resolve_table_token(new))

    def test_codes_are_not_the_table_number(self):
        token = ensure_table_token(table=self.table).qr_token
        self.assertNotIn("2", token.lower()[:1])
        self.assertGreaterEqual(len(token), 30)

    def test_scanning_a_code_leads_to_the_menu_with_the_table_known(self):
        token = ensure_table_token(table=self.table).qr_token
        data = APIClient().get(f"/api/v1/public/t/{token}/").json()
        self.assertEqual(data["table_number"], "2")
        self.assertEqual(data["table_token"], token)
        self.assertTrue(data["menu_token"])

    def test_unknown_code_is_refused(self):
        self.assertEqual(APIClient().get("/api/v1/public/t/not-a-code/").status_code, 404)

    def test_another_restaurants_table_cannot_be_given_a_code_by_this_owner(self):
        foreign = Table.objects.create(restaurant=self.other, number="9")
        response = self.api.post(f"/api/v1/restaurant/tables/{foreign.id}/qr/", {}, format="json")
        self.assertEqual(response.status_code, 404)

    @override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
    def test_a_guest_checks_in_from_the_table_code_without_typing_a_number(self):
        MemorySender.sent = []
        token = ensure_table_token(table=self.table).qr_token
        response = APIClient().post(f"/api/v1/public/r/{self.restaurant_token()}/session/checks/",
                                    {"phone": PHONE, "mode": "dine_in", "table_token": token}, format="json",
                                    HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response.status_code, 201, response.content)
        attempt = PhoneVerificationAttempt.objects.get()
        self.assertEqual(attempt.table, self.table)

    def test_a_table_code_from_another_restaurant_is_refused_for_checkin(self):
        foreign_token = ensure_table_token(table=Table.objects.create(restaurant=self.other, number="7")).qr_token
        response = APIClient().post(f"/api/v1/public/r/{self.restaurant_token()}/session/checks/",
                                    {"phone": PHONE, "mode": "dine_in", "table_token": foreign_token}, format="json",
                                    HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response.json()["error"]["code"], "TABLE_NOT_FOUND")

    def test_dine_in_without_a_code_or_number_is_refused(self):
        response = APIClient().post(f"/api/v1/public/r/{self.restaurant_token()}/session/checks/",
                                    {"phone": PHONE, "mode": "dine_in"}, format="json",
                                    HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response.json()["error"]["code"], "TABLE_REQUIRED")

    def restaurant_token(self):
        from apps.tables.services import ensure_active_qr

        return ensure_active_qr(restaurant=self.restaurant).token


class CardFrameTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Frame", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = User.objects.create_user(phone="+919000001411", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.owner, restaurant=self.restaurant, role="OWNER")
        self.api = APIClient()
        self.api.force_authenticate(self.owner)

    def test_frame_defaults_are_readable(self):
        data = self.api.get("/api/v1/restaurant/branding/").json()
        self.assertEqual(data["frame_background"], "#FFFFFF")
        self.assertEqual(data["header_text"], "")

    def test_owner_can_save_a_frame_design(self):
        response = self.api.patch("/api/v1/restaurant/branding/", {
            "frame_background": "#FDF6E3", "frame_text": "#3B2A1A",
            "header_text": "Scan to order", "footer_text": "Table number printed below",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["header_text"], "Scan to order")

    def test_a_dark_frame_is_refused_because_the_code_would_not_scan(self):
        response = self.api.patch("/api/v1/restaurant/branding/", {"frame_background": "#1E293B"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "FRAME_TOO_DARK")

    def test_frame_text_must_be_readable_on_the_frame(self):
        response = self.api.patch("/api/v1/restaurant/branding/", {"frame_text": "#F5F5F5"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "LOW_CONTRAST")

    def test_overlong_header_is_refused(self):
        response = self.api.patch("/api/v1/restaurant/branding/", {"header_text": "x" * 61}, format="json")
        self.assertEqual(response.json()["error"]["code"], "TEXT_TOO_LONG")
