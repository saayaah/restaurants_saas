from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.delivery import MemorySender
from apps.dining.models import DiningSession
from apps.menu.models import Category, MenuItem, ModifierGroup, ModifierOption
from apps.restaurants.models import Restaurant
from apps.tables.models import Table
from apps.tables.services import ensure_active_qr

from .models import Order

PHONE = "+919000000801"
from django.conf import settings

ORIGIN = settings.CORS_ALLOWED_ORIGINS[0]


def code():
    return [m for m in MemorySender.sent if m["destination"] == PHONE][-1]["code"]


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class OrderPricingAndRulesTests(APITestCase):
    def setUp(self):
        MemorySender.sent = []
        self.restaurant = Restaurant.objects.create(
            name="Priced", status=Restaurant.Status.ACTIVE, accepts_orders=True, enabled_modes=["dine_in"]
        )
        self.qr = ensure_active_qr(restaurant=self.restaurant)
        self.table = Table.objects.create(restaurant=self.restaurant, number="5")
        category = Category.objects.create(restaurant=self.restaurant, name="Mains")
        self.biryani = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="Biryani", price_paise=18000)
        group = ModifierGroup.objects.create(menu_item=self.biryani, name="Spice", min_select=1, max_select=1, is_required=True)
        self.hot = ModifierOption.objects.create(group=group, name="Hot", extra_price_paise=500)
        self.base = f"/api/v1/public/r/{self.qr.token}/session"
        started = self.client.post(f"{self.base}/checks/", {"phone": PHONE, "mode": "dine_in", "table_number": "5"},
                                   format="json", HTTP_ORIGIN=ORIGIN)
        self.client.post(f"{self.base}/checks/{started.json()['check_id']}/confirm/", {"code": code()},
                         format="json", HTTP_ORIGIN=ORIGIN)

    def post_order(self, key="p-1", items=None, **extra):
        payload = {"mode": "dine_in", "idempotency_key": key,
                   "items": items or [{"menu_item_id": str(self.biryani.id), "quantity": 2,
                                       "option_ids": [str(self.hot.id)]}]}
        payload.update(extra)
        return self.client.post(f"{self.base}/orders/", payload, format="json", HTTP_ORIGIN=ORIGIN)

    def test_total_is_calculated_on_the_server_and_client_prices_are_ignored(self):
        response = self.post_order(items=[{"menu_item_id": str(self.biryani.id), "quantity": 2,
                                           "option_ids": [str(self.hot.id)], "price": "1.00"}], total="1.00")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["total"], "370.00")  # (180 + 5) x 2

    def test_required_option_must_be_chosen(self):
        response = self.post_order(items=[{"menu_item_id": str(self.biryani.id), "quantity": 1, "option_ids": []}])
        codes = [i["code"] for i in response.json()["error"]["details"]["issues"]]
        self.assertIn("SELECTION_REQUIRED", codes)

    def test_refused_cart_saves_nothing_and_the_same_key_can_be_retried(self):
        self.biryani.is_available = False
        self.biryani.save()
        refused = self.post_order(key="retry-me")
        self.assertEqual(refused.status_code, 422)
        self.assertFalse(Order.objects.exists())
        self.biryani.is_available = True
        self.biryani.save()
        self.assertEqual(self.post_order(key="retry-me").status_code, 201)

    def test_mode_must_match_the_session(self):
        response = self.post_order(mode="self_service")
        self.assertEqual(response.json()["error"]["code"], "MODE_NOT_AVAILABLE")

    def test_orders_belong_to_the_session_and_display_numbers_increase(self):
        self.post_order(key="a")
        self.post_order(key="b")
        self.assertEqual(sorted(Order.objects.values_list("display_number", flat=True)), [1, 2])
        self.assertEqual(Order.objects.first().dining_session, DiningSession.objects.get())

    def test_cart_validate_prices_without_saving(self):
        response = self.client.post(f"/api/v1/public/r/{self.qr.token}/cart/validate/",
                                    {"mode": "dine_in", "items": [{"menu_item_id": str(self.biryani.id), "quantity": 1,
                                                                   "option_ids": [str(self.hot.id)]}]},
                                    format="json")
        self.assertEqual(response.json()["total"], "185.00")
        self.assertEqual(Order.objects.count(), 0)
