from datetime import date, datetime, timedelta

from django.conf import settings
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.dining.models import DiningSession
from apps.menu.models import Category, MenuItem
from apps.ordering.models import Order
from apps.restaurants.models import Restaurant, RestaurantMembership

from .models import LedgerEntry, SettlementPayment, Statement
from .services import generate_statements, record_completed_order, statement_payload

WEDNESDAY = date(2026, 11, 11)          # statements cover Mon 2 Nov to Sun 8 Nov 2026
LAST_WEEK_TIME = timezone.make_aware(datetime(2026, 11, 4, 10, 0))


def make_restaurant(name, phone_suffix):
    restaurant = Restaurant.objects.create(name=name, status="ACTIVE", accepts_orders=True, enabled_modes=["dine_in"])
    owner = User.objects.create_user(phone=f"+91900000{phone_suffix}", password="Sturdy-Passw0rd!")
    RestaurantMembership.objects.create(user=owner, restaurant=restaurant, role="OWNER")
    return restaurant, owner


def insert_commission_row(restaurant, order, when):
    """Test helper: write a commission row with a chosen date. Inserts are allowed; only changes are blocked."""
    import uuid

    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO commissions_ledgerentry "
            "(id, restaurant_id, order_id, entry_type, amount_paise, reason, created_by_id, created_at) "
            "VALUES (%s, %s, %s, 'COMMISSION', 100, %s, NULL, %s)",
            [str(uuid.uuid4()), str(restaurant.id), str(order.id), f"Completed order #{order.display_number}", when],
        )


def add_completed_orders(restaurant, count, when=LAST_WEEK_TIME):
    category, _ = Category.objects.get_or_create(restaurant=restaurant, name="Food")
    item, _ = MenuItem.objects.get_or_create(restaurant=restaurant, category=category, name="Dosa",
                                             defaults={"price_paise": 12000})
    for n in range(count):
        session = DiningSession.objects.create(restaurant=restaurant, identity_hmac=None,
                                               expires_at=timezone.now() + timedelta(hours=1))
        order = Order.objects.create(restaurant=restaurant, dining_session=session, mode="self_service",
                                     status="COMPLETED", display_number=Order.objects.count() + 1,
                                     subtotal_paise=12000, total_paise=12000, idempotency_key=f"k{n}{restaurant.id}")
        insert_commission_row(restaurant, order, when)


class LedgerTests(APITestCase):
    def setUp(self):
        self.restaurant, self.owner = make_restaurant("Ledger", "4001")

    def test_completed_order_creates_exactly_one_commission_entry(self):
        category = Category.objects.create(restaurant=self.restaurant, name="A")
        session = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                               expires_at=timezone.now() + timedelta(hours=1))
        order = Order.objects.create(restaurant=self.restaurant, dining_session=session, mode="self_service",
                                     status="READY", display_number=1, subtotal_paise=500, total_paise=500,
                                     idempotency_key="one")
        from apps.ordering.status import change_status
        change_status(restaurant=self.restaurant, order_id=order.id, to_status="COMPLETED",
                      actor=self.owner, role="OWNER")
        record_completed_order(order=order)          # a second attempt changes nothing
        self.assertEqual(LedgerEntry.objects.filter(order=order, entry_type="COMMISSION").count(), 1)
        self.assertEqual(LedgerEntry.objects.get(order=order).amount_paise, 100)

    def test_rejected_order_creates_no_commission(self):
        session = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                               expires_at=timezone.now() + timedelta(hours=1))
        order = Order.objects.create(restaurant=self.restaurant, dining_session=session, mode="self_service",
                                     status="RECEIVED", display_number=1, subtotal_paise=500, total_paise=500,
                                     idempotency_key="rej")
        from apps.ordering.status import change_status
        change_status(restaurant=self.restaurant, order_id=order.id, to_status="REJECTED",
                      actor=self.owner, role="OWNER", reason="Out of stock")
        self.assertFalse(LedgerEntry.objects.filter(order=order).exists())


class StatementTests(APITestCase):
    def setUp(self):
        self.restaurant, self.owner = make_restaurant("Weekly", "4002")
        self.admin = User.objects.create_user(phone="+919000004099", password="Sturdy-Passw0rd!", is_platform_admin=True)

    def test_statement_covers_last_week_and_amount_is_orders_times_one_rupee(self):
        add_completed_orders(self.restaurant, 3)
        add_completed_orders(self.restaurant, 2, when=timezone.make_aware(datetime(2026, 11, 20, 10)))  # this week, not billed yet
        created = generate_statements(today=WEDNESDAY)
        self.assertEqual(created, 1)
        statement = Statement.objects.get()
        self.assertEqual(statement.period_start, date(2026, 11, 2))
        self.assertEqual(statement.period_end, date(2026, 11, 8))
        self.assertEqual(statement.order_count, 3)
        self.assertEqual(statement.amount_paise, 300)

    def test_running_again_does_not_duplicate_a_statement(self):
        add_completed_orders(self.restaurant, 2)
        generate_statements(today=WEDNESDAY)
        self.assertEqual(generate_statements(today=WEDNESDAY), 0)
        self.assertEqual(Statement.objects.count(), 1)

    def test_grace_period_is_three_days_from_statement_date(self):
        add_completed_orders(self.restaurant, 1)
        generate_statements(today=WEDNESDAY)
        statement = Statement.objects.get()
        self.assertEqual((statement.due_at - statement.issued_at).days, 3)

    def test_overdue_after_grace_period(self):
        add_completed_orders(self.restaurant, 1)
        generate_statements(today=WEDNESDAY)
        statement = Statement.objects.get()
        statement.due_at = timezone.now() - timedelta(minutes=1)
        self.assertTrue(statement_payload(statement)["overdue"])

    @override_settings(PLATFORM_UPI_ID="collect@examplebank", PLATFORM_UPI_NAME="Platform Name")
    def test_payment_qr_carries_the_statement_amount(self):
        add_completed_orders(self.restaurant, 4)
        generate_statements(today=WEDNESDAY)
        data = statement_payload(Statement.objects.get())
        self.assertIn("pa=collect@examplebank", data["upi_qr_data"])
        self.assertIn("am=4.00", data["upi_qr_data"])

    @override_settings(PLATFORM_UPI_ID="")
    def test_no_qr_until_platform_upi_is_configured(self):
        add_completed_orders(self.restaurant, 1)
        generate_statements(today=WEDNESDAY)
        self.assertIsNone(statement_payload(Statement.objects.get())["upi_qr_data"])


class SettlementTests(APITestCase):
    def setUp(self):
        self.restaurant, self.owner = make_restaurant("Settle", "4003")
        self.other, self.other_owner = make_restaurant("Other", "4004")
        self.admin = User.objects.create_user(phone="+919000004099", password="Sturdy-Passw0rd!", is_platform_admin=True)
        add_completed_orders(self.restaurant, 2)
        generate_statements(today=WEDNESDAY)
        self.statement = Statement.objects.get(restaurant=self.restaurant)
        self.owner_api = APIClient()
        self.owner_api.force_authenticate(self.owner)
        self.admin_api = APIClient()
        self.admin_api.force_authenticate(self.admin)

    def submit(self, reference="ab12CD34567"):
        return self.owner_api.post(f"/api/v1/restaurant/statements/{self.statement.id}/payment/",
                                   {"reference": reference}, format="json")

    def test_reference_is_stored_in_capitals_and_checked_for_format(self):
        self.assertEqual(self.submit("ab12cd34567").status_code, 201)
        self.assertEqual(SettlementPayment.objects.get().reference, "AB12CD34567")
        bad = self.submit("no")
        self.assertEqual(bad.json()["error"]["code"], "INVALID_REFERENCE")

    def test_one_reference_cannot_be_used_twice_even_by_another_restaurant(self):
        self.submit("DUPLICATE123")
        other_statement = Statement.objects.create(restaurant=self.other, period_start=date(2026, 11, 2),
                                                   period_end=date(2026, 11, 8), order_count=1, amount_paise=100,
                                                   issued_at=timezone.now(), due_at=timezone.now())
        other_api = APIClient()
        other_api.force_authenticate(self.other_owner)
        response = other_api.post(f"/api/v1/restaurant/statements/{other_statement.id}/payment/",
                                  {"reference": "DUPLICATE123"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "REFERENCE_ALREADY_USED")

    def test_owner_cannot_see_another_restaurants_statements(self):
        response = self.owner_api.get("/api/v1/restaurant/commissions/summary/")
        ids = [s["id"] for s in response.json()["statements"]]
        self.assertEqual(ids, [str(self.statement.id)])

    def test_only_admin_can_verify_and_verifying_marks_statement_paid(self):
        payment = self.submit("VERIFYME0001").json()
        payment_id = SettlementPayment.objects.get().id
        self.assertEqual(self.owner_api.post(f"/api/v1/admin/settlements/{payment_id}/verify/", {}, format="json").status_code, 403)
        self.assertEqual(self.admin_api.post(f"/api/v1/admin/settlements/{payment_id}/verify/", {"note": "Matched"}, format="json").status_code, 200)
        self.statement.refresh_from_db()
        self.assertEqual(self.statement.status, "PAID")
        self.assertIsNotNone(self.statement.paid_at)

    def test_rejection_needs_a_note_and_keeps_statement_open(self):
        self.submit("REJECTME0001")
        payment_id = SettlementPayment.objects.get().id
        self.assertEqual(self.admin_api.post(f"/api/v1/admin/settlements/{payment_id}/reject/", {"note": ""}, format="json").status_code, 422)
        self.assertEqual(self.admin_api.post(f"/api/v1/admin/settlements/{payment_id}/reject/", {"note": "Not in bank"}, format="json").status_code, 200)
        self.statement.refresh_from_db()
        self.assertEqual(self.statement.status, "OPEN")

    def test_a_second_reference_cannot_be_sent_while_one_is_waiting(self):
        self.submit("FIRSTREF0001")
        self.assertEqual(self.submit("SECONDREF001").json()["error"]["code"], "PAYMENT_PENDING")

    def test_restricting_for_unpaid_commission_stops_new_orders(self):
        response = self.admin_api.post(f"/api/v1/admin/restaurants/{self.restaurant.id}/restrict/",
                                       {"reason": "Statement unpaid after grace period"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.status, "RESTRICTED")


class SessionCommissionTests(APITestCase):
    def setUp(self):
        from apps.ordering.status import change_status

        self.change_status = change_status
        self.restaurant, self.owner = make_restaurant("Per Session", "4005")

    def order_in(self, session, key, display_number):
        return Order.objects.create(restaurant=self.restaurant, dining_session=session, mode="self_service",
                                    status="READY", display_number=display_number, subtotal_paise=500,
                                    total_paise=500, idempotency_key=key)

    def test_two_orders_from_one_table_session_are_charged_once(self):
        session = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                               expires_at=timezone.now() + timedelta(hours=1))
        first = self.order_in(session, "s1", 1)
        second = self.order_in(session, "s2", 2)
        self.change_status(restaurant=self.restaurant, order_id=first.id, to_status="COMPLETED",
                           actor=self.owner, role="OWNER")
        self.change_status(restaurant=self.restaurant, order_id=second.id, to_status="COMPLETED",
                           actor=self.owner, role="OWNER")
        self.assertEqual(LedgerEntry.objects.filter(restaurant=self.restaurant,
                                                    entry_type="COMMISSION").count(), 1)

    def test_two_different_table_sessions_are_charged_twice(self):
        a = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                         expires_at=timezone.now() + timedelta(hours=1))
        b = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                         expires_at=timezone.now() + timedelta(hours=1))
        for n, session in enumerate([a, b], start=1):
            order = self.order_in(session, f"t{n}", 10 + n)
            self.change_status(restaurant=self.restaurant, order_id=order.id, to_status="COMPLETED",
                               actor=self.owner, role="OWNER")
        self.assertEqual(LedgerEntry.objects.filter(restaurant=self.restaurant,
                                                    entry_type="COMMISSION").count(), 2)
