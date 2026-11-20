from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.delivery import MemorySender
from apps.customers.models import PhoneVerificationAttempt
from apps.dining.auth import cookie_name, hash_token, identity_for
from apps.dining.models import DiningSession
from apps.dining.services import establish_or_restore
from apps.menu.models import Category, MenuItem
from apps.ordering.models import Order
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.models import Table
from apps.tables.services import ensure_active_qr

GUEST_A = "+919000000701"
GUEST_B = "+919000000702"
GUEST_C = "+919000000703"
ORIGIN = settings.CORS_ALLOWED_ORIGINS[0]


def code_for(phone):
    return [m for m in MemorySender.sent if m["destination"] == phone][-1]["code"]


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class SessionTestBase(APITestCase):
    def setUp(self):
        MemorySender.sent = []
        self.restaurant = Restaurant.objects.create(
            name="Session Cafe", status=Restaurant.Status.ACTIVE, accepts_orders=True,
            enabled_modes=["dine_in", "self_service"],
        )
        self.qr = ensure_active_qr(restaurant=self.restaurant)
        self.table2 = Table.objects.create(restaurant=self.restaurant, number="2")
        self.table5 = Table.objects.create(restaurant=self.restaurant, number="5")
        category = Category.objects.create(restaurant=self.restaurant, name="Mains")
        self.item = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="Biryani", price_paise=18000)

    @property
    def base(self):
        return f"/api/v1/public/r/{self.qr.token}/session"

    def open_session(self, phone=GUEST_A, table="2", client=None):
        """Run the check and confirm steps, using the cookie jar of `client` (default: self.client)."""
        client = client or self.client
        started = client.post(f"{self.base}/checks/", {"phone": phone, "mode": "dine_in", "table_number": table},
                              format="json", HTTP_ORIGIN=ORIGIN)
        self.assertEqual(started.status_code, 201, started.content)
        response = client.post(f"{self.base}/checks/{started.json()['check_id']}/confirm/",
                               {"code": code_for(phone)}, format="json", HTTP_ORIGIN=ORIGIN)
        self.assertEqual(response.status_code, 200, response.content)
        return response

    def order(self, client=None, key="k-1", mode="dine_in", **extra):
        client = client or self.client
        payload = {"mode": mode, "idempotency_key": key,
                   "items": [{"menu_item_id": str(self.item.id), "quantity": 1}]}
        payload.update(extra)
        return client.post(f"{self.base}/orders/", payload, format="json", HTTP_ORIGIN=ORIGIN)


class FirstVisitTests(SessionTestBase):
    def test_first_visit_opens_session_and_sets_httponly_cookie(self):
        response = self.open_session()
        self.assertEqual(response.json()["table_number"], "2")
        cookie = response.cookies[cookie_name(self.restaurant)]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(DiningSession.objects.count(), 1)

    def test_raw_phone_and_raw_token_are_never_stored(self):
        response = self.open_session()
        raw = response.cookies[cookie_name(self.restaurant)].value
        session = DiningSession.objects.get()
        self.assertEqual(session.session_token_hash, hash_token(raw))
        self.assertNotEqual(session.session_token_hash, raw)
        self.assertEqual(session.identity_hmac, identity_for(self.restaurant.id, GUEST_A))
        self.assertNotIn(GUEST_A, session.identity_hmac)
        attempt = PhoneVerificationAttempt.objects.get()
        self.assertIsNone(attempt.phone)
        self.assertEqual(attempt.code_hash, "")

    def test_a_guest_cannot_choose_a_table_at_checkout_time_by_changing_the_request(self):
        self.open_session(table="2")
        self.order(key="k-table")
        self.assertEqual(Order.objects.get().table, self.table2)


class ReturnVisitTests(SessionTestBase):
    def test_return_with_cookie_needs_no_phone_or_code(self):
        self.open_session()
        session_id = DiningSession.objects.get().id
        response = self.client.get(f"{self.base}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["table_number"], "2")
        self.assertEqual(DiningSession.objects.count(), 1)
        self.assertEqual(DiningSession.objects.get().id, session_id)

    def test_later_orders_reuse_the_session_with_no_new_code(self):
        self.open_session()
        first = self.order(key="k-1")
        second = self.order(key="k-2")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(len(MemorySender.sent), 1)  # only the first code was ever sent
        self.assertEqual(Order.objects.filter(dining_session=DiningSession.objects.get()).count(), 2)

    def test_same_guest_same_table_restores_rather_than_duplicates(self):
        self.open_session(phone=GUEST_A)
        new_device = self.client_class()
        self.open_session(phone=GUEST_A, client=new_device)
        self.assertEqual(DiningSession.objects.filter(status="ACTIVE").count(), 1)


class MultiGuestTests(SessionTestBase):
    def test_four_strangers_at_one_table_get_four_separate_sessions(self):
        guests = [GUEST_A, GUEST_B, GUEST_C, "+919000000704"]
        for index, phone in enumerate(guests):
            client = self.client_class()
            self.open_session(phone=phone, table="2", client=client)
            self.order(client=client, key=f"k-{index}")
        sessions = DiningSession.objects.filter(table=self.table2, status="ACTIVE")
        self.assertEqual(sessions.count(), 4)
        self.assertEqual(Order.objects.count(), 4)
        for session in sessions:
            self.assertEqual(session.orders.count(), 1)

    def test_one_guest_can_place_several_orders_that_stay_separate(self):
        self.open_session()
        self.order(key="a")
        self.order(key="b")
        self.assertEqual(Order.objects.count(), 2)
        self.assertEqual(len({o.id for o in Order.objects.all()}), 2)

    def test_a_browser_holding_a_session_cannot_start_a_different_guest_at_that_restaurant(self):
        self.open_session(phone=GUEST_A, table="2")
        started = self.client.post(f"{self.base}/checks/", {"phone": GUEST_B, "mode": "dine_in", "table_number": "5"},
                                   format="json", HTTP_ORIGIN=ORIGIN)
        response = self.client.post(f"{self.base}/checks/{started.json()['check_id']}/confirm/",
                                    {"code": code_for(GUEST_B)}, format="json", HTTP_ORIGIN=ORIGIN)
        self.assertEqual(response.json()["error"]["code"], "SESSION_ELSEWHERE")


class TokenIsolationTests(SessionTestBase):
    def test_guest_sees_only_their_own_orders(self):
        a_client = self.client_class()
        b_client = self.client_class()
        self.open_session(phone=GUEST_A, table="2", client=a_client)
        self.open_session(phone=GUEST_B, table="5", client=b_client)
        self.order(client=a_client, key="a-1")
        self.order(client=b_client, key="b-1")
        a_view = a_client.get(f"{self.base}/").json()
        self.assertEqual(len(a_view["orders"]), 1)
        self.assertEqual(a_view["table_number"], "2")

    def test_a_guest_cannot_open_another_guests_order_by_id(self):
        self.open_session()
        self.order(key="x")
        order_id = Order.objects.get().id
        other = self.client_class()
        self.open_session(phone=GUEST_B, table="5", client=other)
        response = other.get(f"{self.base}/")
        self.assertNotIn(str(order_id), response.content.decode())

    def test_cookie_from_another_restaurant_is_not_accepted(self):
        self.open_session()
        other = Restaurant.objects.create(name="Other", status=Restaurant.Status.ACTIVE, accepts_orders=True,
                                          enabled_modes=["dine_in"])
        other_qr = ensure_active_qr(restaurant=other)
        self.client.cookies[cookie_name(other)] = self.client.cookies[cookie_name(self.restaurant)].value
        response = self.client.get(f"/api/v1/public/r/{other_qr.token}/session/")
        self.assertEqual(response.status_code, 401)


class ExpiryAndClosureTests(SessionTestBase):
    def test_expired_session_refuses_orders_and_clears_identity(self):
        self.open_session()
        DiningSession.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.order(key="late")
        self.assertEqual(response.json()["error"]["code"], "SESSION_EXPIRED")
        session = DiningSession.objects.get()
        self.assertEqual(session.status, "EXPIRED")
        self.assertIsNone(session.identity_hmac)
        self.assertIsNone(session.session_token_hash)

    def test_expire_command_closes_idle_sessions(self):
        self.open_session()
        DiningSession.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        call_command("expire_dining_sessions")
        self.assertEqual(DiningSession.objects.get().status, "EXPIRED")

    def test_activity_extends_the_session(self):
        self.open_session()
        before = DiningSession.objects.get().expires_at
        DiningSession.objects.update(last_activity_at=timezone.now() - timedelta(hours=2))
        self.client.get(f"{self.base}/")
        self.assertGreater(DiningSession.objects.get().expires_at, before - timedelta(seconds=1))

    def test_completed_session_refuses_new_orders(self):
        self.open_session()
        DiningSession.objects.update(status="COMPLETED", completed_at=timezone.now())
        response = self.order(key="after-close")
        self.assertEqual(response.json()["error"]["code"], "SESSION_CLOSED")

    def test_mark_cleaned_is_refused_while_a_guest_is_seated(self):
        from rest_framework.test import APIClient

        from apps.accounts.models import User

        owner = User.objects.create_user(phone="+919000000799", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=owner, restaurant=self.restaurant, role=RestaurantMembership.Role.OWNER)
        self.open_session(table="2")
        owner_api = APIClient()
        owner_api.force_authenticate(owner)
        response = owner_api.post(f"/api/v1/restaurant/tables/{self.table2.id}/mark-cleaned/", {}, format="json")
        self.assertEqual(response.json()["error"]["code"], "TABLE_OCCUPIED")


class IdempotencyAndConcurrencyTests(SessionTestBase):
    def test_repeated_key_creates_one_order(self):
        self.open_session()
        first = self.order(key="same")
        second = self.order(key="same")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()["created"])
        self.assertEqual(Order.objects.count(), 1)

    def test_missing_key_is_refused(self):
        self.open_session()
        response = self.client.post(f"{self.base}/orders/",
                                    {"mode": "dine_in", "idempotency_key": "",
                                     "items": [{"menu_item_id": str(self.item.id), "quantity": 1}]},
                                    format="json", HTTP_ORIGIN=ORIGIN)
        self.assertEqual(response.status_code, 400)

    def test_database_refuses_two_active_sessions_for_one_guest_at_one_table(self):
        raw_identity = identity_for(self.restaurant.id, GUEST_A)
        DiningSession.objects.create(restaurant=self.restaurant, table=self.table2, identity_hmac=raw_identity,
                                     expires_at=timezone.now() + timedelta(hours=1))
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DiningSession.objects.create(restaurant=self.restaurant, table=self.table2,
                                             identity_hmac=raw_identity,
                                             expires_at=timezone.now() + timedelta(hours=1))

    def test_establishing_twice_for_the_same_guest_yields_one_session(self):
        identity = identity_for(self.restaurant.id, GUEST_A)
        with transaction.atomic():
            establish_or_restore(restaurant=self.restaurant, table=self.table2, identity=identity)
        with transaction.atomic():
            _, _, restored = establish_or_restore(restaurant=self.restaurant, table=self.table2, identity=identity)
        self.assertTrue(restored)
        self.assertEqual(DiningSession.objects.count(), 1)


class OriginTests(SessionTestBase):
    def test_foreign_origin_is_refused(self):
        self.open_session()
        response = self.client.post(f"{self.base}/orders/",
                                    {"mode": "dine_in", "idempotency_key": "x",
                                     "items": [{"menu_item_id": str(self.item.id), "quantity": 1}]},
                                    format="json", HTTP_ORIGIN="https://evil.example")
        self.assertEqual(response.json()["error"]["code"], "ORIGIN_NOT_ALLOWED")

    def test_cookie_post_without_origin_is_refused(self):
        self.open_session()
        response = self.client.post(f"{self.base}/orders/",
                                    {"mode": "dine_in", "idempotency_key": "x",
                                     "items": [{"menu_item_id": str(self.item.id), "quantity": 1}]},
                                    format="json")
        self.assertEqual(response.json()["error"]["code"], "ORIGIN_REQUIRED")


class SelfServiceRefusedTests(SessionTestBase):
    """Self-service is switched off for now. It must be refused everywhere, not only hidden on screen."""

    def test_self_service_check_is_refused(self):
        response = self.client.post(f"{self.base}/checks/", {"phone": GUEST_A, "mode": "self_service"},
                                    format="json", HTTP_ORIGIN=ORIGIN)
        self.assertEqual(response.json()["error"]["code"], "MODE_NOT_AVAILABLE")

    def test_self_service_order_is_refused_even_on_an_older_restaurant_setting(self):
        self.open_session()
        self.restaurant.enabled_modes = ["dine_in", "self_service"]
        self.restaurant.save()
        response = self.order(mode="self_service", key="ss")
        self.assertEqual(response.json()["error"]["code"], "MODE_NOT_AVAILABLE")
