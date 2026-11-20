"""Access checks across the app (Phase 8).

Every screen that acts on one record is tried with another restaurant's record.
The answer must always be "not found" or "forbidden", never a change.
"""
from datetime import timedelta

from django.db import IntegrityError, connection, transaction
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.billing.models import Bill, BillRequest, Payment
from apps.dining.auth import identity_for
from apps.dining.models import DiningSession
from apps.commissions.models import LedgerEntry
from apps.menu.models import Category, MenuItem, ModifierGroup
from apps.ordering.models import Order, OrderStatusHistory
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.models import Table


def owner_api(phone, restaurant):
    user = User.objects.create_user(phone=phone, password="Sturdy-Passw0rd!")
    RestaurantMembership.objects.create(user=user, restaurant=restaurant, role="OWNER")
    client = APIClient()
    client.force_authenticate(user)
    return client, user


class CrossTenantTests(APITestCase):
    """Owner B must not be able to touch restaurant A's records."""

    def setUp(self):
        self.a = Restaurant.objects.create(name="A", status="ACTIVE", accepts_orders=True, enabled_modes=["dine_in"])
        self.b = Restaurant.objects.create(name="B", status="ACTIVE", accepts_orders=True, enabled_modes=["dine_in"])
        self.client_b, _ = owner_api("+919000000701", self.b)
        category = Category.objects.create(restaurant=self.a, name="Mains")
        self.item = MenuItem.objects.create(restaurant=self.a, category=category, name="Dosa", price_paise=100)
        self.group = ModifierGroup.objects.create(menu_item=self.item, name="Spice")
        self.table = Table.objects.create(restaurant=self.a, number="1")
        self.session = DiningSession.objects.create(restaurant=self.a, table=self.table,
                                                    identity_hmac=identity_for(self.a.id, "+919000000702"),
                                                    expires_at=timezone.now() + timedelta(hours=1))
        self.order = Order.objects.create(restaurant=self.a, dining_session=self.session, table=self.table,
                                          mode="dine_in", status="READY", display_number=1,
                                          subtotal_paise=100, total_paise=100, idempotency_key="x")
        self.bill = Bill.objects.create(restaurant=self.a, session=self.session, total_paise=100)
        self.request = BillRequest.objects.create(restaurant=self.a, session=self.session)

    def test_other_owner_cannot_read_or_change_any_of_these_records(self):
        cases = [
            ("patch", f"/api/v1/restaurant/categories/{self.item.category_id}/", {"name": "Hacked"}),
            ("patch", f"/api/v1/restaurant/items/{self.item.id}/", {"price_rupees": "1.00"}),
            ("patch", f"/api/v1/restaurant/modifier-groups/{self.group.id}/", {"name": "Hacked"}),
            ("patch", f"/api/v1/restaurant/tables/{self.table.id}/", {"number": "99"}),
            ("post", f"/api/v1/restaurant/tables/{self.table.id}/mark-cleaned/", {}),
            ("get", f"/api/v1/restaurant/sessions/{self.session.id}/", None),
            ("post", f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}),
            ("post", f"/api/v1/restaurant/sessions/{self.session.id}/close/", {}),
            ("post", f"/api/v1/restaurant/bills/{self.bill.id}/payments/", {"amount": "1.00", "method": "CASH"}),
            ("post", f"/api/v1/restaurant/bills/{self.bill.id}/void/", {"reason": "x"}),
            ("post", f"/api/v1/restaurant/bill-requests/{self.request.id}/status/", {"to_status": "PROCESSING"}),
            ("post", f"/api/v1/restaurant/orders/{self.order.id}/status/", {"to_status": "COMPLETED"}),
        ]
        for method, url, body in cases:
            if method == "get":
                response = self.client_b.get(url)
            else:
                response = getattr(self.client_b, method)(url, body or {}, format="json")
            self.assertIn(response.status_code, (403, 404), f"{method} {url} returned {response.status_code}")
        self.item.refresh_from_db()
        self.bill.refresh_from_db()
        self.assertEqual(self.item.price_paise, 100)
        self.assertEqual(self.bill.status, "ISSUED")
        self.assertEqual(Payment.objects.count(), 0)

    def test_owner_listings_never_include_other_restaurants(self):
        self.assertEqual(self.client_b.get("/api/v1/restaurant/items/").json(), [])
        self.assertEqual(self.client_b.get("/api/v1/restaurant/sessions/").json(), [])
        self.assertEqual(self.client_b.get("/api/v1/restaurant/tables/").json(), [])

    def test_every_owner_screen_refuses_anonymous_visitors(self):
        anonymous = APIClient()
        for url in ["/api/v1/restaurant/items/", "/api/v1/restaurant/sessions/", "/api/v1/restaurant/bill-requests/",
                    "/api/v1/restaurant/commissions/summary/", "/api/v1/restaurant/branding/"]:
            self.assertEqual(anonymous.get(url).status_code, 401, url)


class StaffRoleTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Roles", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.kitchen = User.objects.create_user(phone="+919000000711", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.kitchen, restaurant=self.restaurant, role="KITCHEN")
        self.api = APIClient()
        self.api.force_authenticate(self.kitchen)

    def test_kitchen_staff_cannot_reach_any_owner_only_screen(self):
        for url in ["/api/v1/restaurant/items/", "/api/v1/restaurant/tables/", "/api/v1/restaurant/qr/",
                    "/api/v1/restaurant/settings/", "/api/v1/restaurant/branding/", "/api/v1/restaurant/sessions/",
                    "/api/v1/restaurant/bill-requests/", "/api/v1/restaurant/commissions/summary/",
                    "/api/v1/restaurant/staff/"]:
            self.assertEqual(self.api.get(url).status_code, 403, url)

    def test_kitchen_staff_cannot_reach_the_super_admin(self):
        self.assertEqual(self.api.get("/api/v1/admin/registrations/").status_code, 403)
        self.assertEqual(self.api.get("/api/v1/admin/platform/stats/").status_code, 403)
        self.assertEqual(self.api.get("/api/v1/admin/settlements/").status_code, 403)


class PermanentRecordTests(APITestCase):
    """The database itself refuses to change or delete permanent records (migration core 0002)."""

    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Ledger", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.user = User.objects.create_user(phone="+919000000721", password="Sturdy-Passw0rd!")
        from apps.core.models import AuditLog

        self.audit = AuditLog.objects.create(action="TEST", entity_type="x", entity_id="1")

    def test_audit_log_cannot_be_changed(self):
        from apps.core.models import AuditLog

        with self.assertRaises(Exception) as ctx:
            with transaction.atomic():
                AuditLog.objects.filter(pk=self.audit.pk).update(action="HIDDEN")
        self.assertIn("permanent", str(ctx.exception))
        self.assertEqual(AuditLog.objects.get(pk=self.audit.pk).action, "TEST")

    def test_audit_log_cannot_be_deleted(self):
        from apps.core.models import AuditLog

        with self.assertRaises(Exception):
            with transaction.atomic():
                AuditLog.objects.filter(pk=self.audit.pk).delete()
        self.assertTrue(AuditLog.objects.filter(pk=self.audit.pk).exists())

    def test_commission_entry_cannot_be_changed_or_removed(self):
        entry = LedgerEntry.objects.create(restaurant=self.restaurant, entry_type="ADJUSTMENT",
                                           amount_paise=50, reason="test")
        with self.assertRaises(Exception):
            with transaction.atomic():
                LedgerEntry.objects.filter(pk=entry.pk).update(amount_paise=0)
        with self.assertRaises(Exception):
            with transaction.atomic():
                LedgerEntry.objects.filter(pk=entry.pk).delete()
        self.assertEqual(LedgerEntry.objects.get(pk=entry.pk).amount_paise, 50)

    def test_order_status_history_cannot_be_rewritten(self):
        session = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                               expires_at=timezone.now() + timedelta(hours=1))
        order = Order.objects.create(restaurant=self.restaurant, dining_session=session, mode="self_service",
                                     status="RECEIVED", display_number=1, subtotal_paise=100, total_paise=100,
                                     idempotency_key="h")
        history = OrderStatusHistory.objects.create(order=order, to_status="RECEIVED", actor_role="CUSTOMER")
        with self.assertRaises(Exception):
            with transaction.atomic():
                OrderStatusHistory.objects.filter(pk=history.pk).update(to_status="COMPLETED")
        with self.assertRaises(Exception):
            with transaction.atomic():
                OrderStatusHistory.objects.filter(pk=history.pk).delete()


class LoginProtectionSweepTests(APITestCase):
    def test_login_without_a_password_is_a_validation_error_not_a_crash(self):
        response = self.client.post("/api/v1/auth/login/", {"phone": "+919000000731"}, format="json")
        self.assertEqual(response.status_code, 400)
