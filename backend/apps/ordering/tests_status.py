from datetime import timedelta
from unittest.mock import patch

from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from django.conf import settings
from django.test import TransactionTestCase, override_settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.dining.models import DiningSession
from apps.menu.models import Category, MenuItem
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.models import Table

from .models import Order, OrderStatusHistory
from .status import change_status

ORIGIN = (b"origin", settings.CORS_ALLOWED_ORIGINS[0].encode())


def make_staff(phone, restaurant, role):
    user = User.objects.create_user(phone=phone, password="Sturdy-Passw0rd!")
    RestaurantMembership.objects.create(user=user, restaurant=restaurant, role=role)
    return user


class StatusRuleTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Kitchen", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = make_staff("+919000000901", self.restaurant, RestaurantMembership.Role.OWNER)
        self.kitchen = make_staff("+919000000902", self.restaurant, RestaurantMembership.Role.KITCHEN)
        table = Table.objects.create(restaurant=self.restaurant, number="3")
        from django.utils import timezone

        session = DiningSession.objects.create(restaurant=self.restaurant, table=table, identity_hmac="a" * 64,
                                               expires_at=timezone.now() + timedelta(hours=1))
        category = Category.objects.create(restaurant=self.restaurant, name="Drinks")
        item = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="Masala tea", price_paise=3000)
        self.order = Order.objects.create(restaurant=self.restaurant, dining_session=session, table=table,
                                          mode="dine_in", display_number=1, subtotal_paise=3000,
                                          total_paise=3000)
        self.order.items.create(menu_item=item, name_snapshot="Masala tea", unit_price_paise=3000, quantity=1,
                                line_total_paise=3000, notes="less sugar")

    def move(self, user, to_status, reason=""):
        self.client.force_authenticate(user)
        return self.client.post(f"/api/v1/kitchen/orders/{self.order.id}/status/",
                                {"to_status": to_status, "reason": reason}, format="json")

    def test_kitchen_can_start_and_mark_ready(self):
        self.assertEqual(self.move(self.kitchen, "PREPARING").status_code, 200)
        self.assertEqual(self.move(self.kitchen, "READY").status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "READY")

    def test_kitchen_cannot_complete_or_reject(self):
        self.move(self.kitchen, "PREPARING")
        self.move(self.kitchen, "READY")
        self.assertEqual(self.move(self.kitchen, "COMPLETED").status_code, 403)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "READY")

    def test_kitchen_cannot_reject_a_new_order(self):
        self.assertEqual(self.move(self.kitchen, "REJECTED", "no milk").status_code, 403)

    def test_owner_completes_and_history_records_who_did_it(self):
        self.move(self.kitchen, "PREPARING")
        self.move(self.kitchen, "READY")
        self.assertEqual(self.move(self.owner, "COMPLETED").status_code, 200)
        last = OrderStatusHistory.objects.filter(order=self.order).order_by("-changed_at").first()
        self.assertEqual(last.to_status, "COMPLETED")
        self.assertEqual(last.actor, self.owner)
        self.assertEqual(last.actor_role, "OWNER")

    def test_invalid_jump_is_refused(self):
        self.assertEqual(self.move(self.owner, "READY").status_code, 409)

    def test_rejection_needs_a_reason(self):
        self.assertEqual(self.move(self.owner, "REJECTED", "").status_code, 422)
        self.assertEqual(self.move(self.owner, "REJECTED", "Out of stock").status_code, 200)

    def test_kitchen_view_shows_no_prices_or_phone_numbers(self):
        self.client.force_authenticate(self.kitchen)
        content = self.client.get("/api/v1/kitchen/orders/").content.decode()
        self.assertIn("less sugar", content)
        self.assertNotIn("total", content)
        self.assertNotIn("price", content)
        self.assertNotIn("+91", content)

    def test_another_restaurants_order_is_not_found(self):
        other = Restaurant.objects.create(name="Other", status="ACTIVE", accepts_orders=True, enabled_modes=["dine_in"])
        other_owner = make_staff("+919000000903", other, RestaurantMembership.Role.OWNER)
        self.client.force_authenticate(other_owner)
        response = self.client.post(f"/api/v1/restaurant/orders/{self.order.id}/status/",
                                    {"to_status": "PREPARING"}, format="json")
        self.assertEqual(response.status_code, 404)


class LiveUpdateTests(TransactionTestCase):
    """Real-time events: a kitchen connection receives a change made by a REST call."""

    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Live", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.kitchen = make_staff("+919000000911", self.restaurant, RestaurantMembership.Role.KITCHEN)
        table = Table.objects.create(restaurant=self.restaurant, number="8")
        from django.utils import timezone
        session = DiningSession.objects.create(restaurant=self.restaurant, table=table, identity_hmac="b" * 64,
                                               expires_at=timezone.now() + timedelta(hours=1))
        self.order = Order.objects.create(restaurant=self.restaurant, dining_session=session, table=table,
                                          mode="dine_in", display_number=1, subtotal_paise=100, total_paise=100)

    @override_settings(CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}})
    async def test_kitchen_connection_receives_status_change(self):
        from config.asgi import application

        communicator = WebsocketCommunicator(application, "/ws/kitchen/", headers=[ORIGIN])
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        token = str(AccessToken.for_user(self.kitchen))
        await communicator.send_json_to({"type": "auth", "token": token})
        ready = await communicator.receive_json_from(timeout=5)
        self.assertEqual(ready["type"], "ready")

        kitchen_user = await database_sync_to_async(lambda: User.objects.get(pk=self.kitchen.pk))()
        await database_sync_to_async(self._change)(kitchen_user)
        event = await communicator.receive_json_from(timeout=5)
        self.assertEqual(event["type"], "order.status_changed")
        self.assertEqual(event["order"]["status"], "PREPARING")
        self.assertEqual(event["order"]["display_number"], 1)
        await communicator.disconnect()

    def _change(self, user):
        from django.db import transaction

        with transaction.atomic():
            change_status(restaurant=self.restaurant, order_id=self.order.id, to_status="PREPARING",
                          actor=user, role="KITCHEN")

    async def test_unauthenticated_kitchen_connection_is_closed(self):
        from config.asgi import application

        communicator = WebsocketCommunicator(application, "/ws/kitchen/", headers=[ORIGIN])
        await communicator.connect()
        await communicator.send_json_to({"type": "auth", "token": "not-a-token"})
        closed = await communicator.receive_output(timeout=5)
        self.assertEqual(closed["type"], "websocket.close")
