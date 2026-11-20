from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.dining.auth import cookie_name, hash_token, identity_for
from apps.dining.models import DiningSession
from apps.menu.models import Category, MenuItem
from apps.ordering.models import Order
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.models import Table
from apps.tables.services import ensure_active_qr

from .models import Bill, BillRequest, Payment


class BillingBase(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(
            name="Bill Cafe", status="ACTIVE", accepts_orders=True,
            enabled_modes=["dine_in"], bill_request_enabled=True,
        )
        self.qr = ensure_active_qr(restaurant=self.restaurant)
        self.owner = User.objects.create_user(phone="+919000001001", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.owner, restaurant=self.restaurant, role="OWNER")
        self.kitchen = User.objects.create_user(phone="+919000001002", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.kitchen, restaurant=self.restaurant, role="KITCHEN")
        self.table = Table.objects.create(restaurant=self.restaurant, number="4")
        category = Category.objects.create(restaurant=self.restaurant, name="Food")
        self.item = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="Dosa", price_paise=12000)
        self.raw = "guest-session-token-for-tests"
        self.session = DiningSession.objects.create(
            restaurant=self.restaurant, table=self.table, identity_hmac=identity_for(self.restaurant.id, "+919000001009"),
            session_token_hash=hash_token(self.raw), expires_at=timezone.now() + timedelta(hours=1),
        )
        self.guest = APIClient()
        self.guest.cookies[cookie_name(self.restaurant)] = self.raw
        self.owner_api = APIClient()
        self.owner_api.force_authenticate(self.owner)
        self.kitchen_api = APIClient()
        self.kitchen_api.force_authenticate(self.kitchen)

    def add_order(self, status="COMPLETED", key="o", amount=12000):
        return Order.objects.create(
            restaurant=self.restaurant, dining_session=self.session, table=self.table, mode="dine_in",
            status=status, display_number=Order.objects.count() + 1, subtotal_paise=amount,
            total_paise=amount, idempotency_key=key,
        )


class BillTests(BillingBase):
    def test_bill_totals_completed_orders_and_excludes_rejected(self):
        self.add_order(status="COMPLETED", key="a", amount=12000)
        self.add_order(status="REJECTED", key="b", amount=5000)
        response = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["total"], "120.00")

    def test_bill_cannot_be_issued_while_orders_are_in_progress(self):
        self.add_order(status="PREPARING", key="p")
        response = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json")
        self.assertEqual(response.json()["error"]["code"], "ORDERS_IN_PROGRESS")

    def test_partial_then_full_payment_marks_bill_paid(self):
        self.add_order(key="a")
        bill = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json").json()
        url = f"/api/v1/restaurant/bills/{bill['id']}/payments/"
        self.assertEqual(self.owner_api.post(url, {"amount": "50.00", "method": "CASH"}, format="json").status_code, 201)
        final = self.owner_api.post(url, {"amount": "70.00", "method": "CARD"}, format="json").json()
        self.assertEqual(final["status"], "PAID")
        self.assertEqual(final["balance"], "0.00")
        self.assertEqual(Payment.objects.count(), 2)

    def test_overpayment_is_refused(self):
        self.add_order(key="a")
        bill = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json").json()
        response = self.owner_api.post(f"/api/v1/restaurant/bills/{bill['id']}/payments/",
                                       {"amount": "500.00", "method": "CASH"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "INVALID_AMOUNT")

    def test_bill_with_payments_cannot_be_voided(self):
        self.add_order(key="a")
        bill = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json").json()
        self.owner_api.post(f"/api/v1/restaurant/bills/{bill['id']}/payments/", {"amount": "10.00", "method": "CASH"}, format="json")
        response = self.owner_api.post(f"/api/v1/restaurant/bills/{bill['id']}/void/", {"reason": "mistake"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "BILL_HAS_PAYMENTS")

    def test_open_bill_locks_new_orders(self):
        from django.conf import settings

        self.add_order(key="a")
        self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json")
        response = self.guest.post(f"/api/v1/public/r/{self.qr.token}/session/orders/",
                                   {"mode": "dine_in", "idempotency_key": "late",
                                    "items": [{"menu_item_id": str(self.item.id), "quantity": 1}]},
                                   format="json", HTTP_ORIGIN=settings.CORS_ALLOWED_ORIGINS[0])
        self.assertEqual(response.json()["error"]["code"], "SESSION_BILLED")

    def test_kitchen_cannot_record_payments(self):
        self.add_order(key="a")
        bill = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json").json()
        response = self.kitchen_api.post(f"/api/v1/restaurant/bills/{bill['id']}/payments/",
                                         {"amount": "10.00", "method": "CASH"}, format="json")
        self.assertEqual(response.status_code, 403)


class SessionClosingTests(BillingBase):
    def test_session_cannot_close_until_bill_is_paid(self):
        self.add_order(key="a")
        bill = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json").json()
        refused = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/close/", {}, format="json")
        self.assertEqual(refused.json()["error"]["code"], "BILL_NOT_PAID")
        self.owner_api.post(f"/api/v1/restaurant/bills/{bill['id']}/payments/", {"amount": "120.00", "method": "UPI_COUNTER"}, format="json")
        closed = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/close/", {}, format="json")
        self.assertEqual(closed.status_code, 200)

    def test_closing_clears_identity_and_token_and_keeps_orders(self):
        self.add_order(key="a")
        bill = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/bill/", {}, format="json").json()
        self.owner_api.post(f"/api/v1/restaurant/bills/{bill['id']}/payments/", {"amount": "120.00", "method": "CASH"}, format="json")
        self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/close/", {}, format="json")
        session = DiningSession.objects.get()
        self.assertEqual(session.status, "COMPLETED")
        self.assertIsNone(session.identity_hmac)
        self.assertIsNone(session.session_token_hash)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(self.guest.get(f"/api/v1/public/r/{self.qr.token}/session/").status_code, 401)

    def test_session_with_only_rejected_orders_closes_without_a_bill(self):
        self.add_order(status="REJECTED", key="r")
        response = self.owner_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/close/", {}, format="json")
        self.assertEqual(response.status_code, 200)

    def test_kitchen_cannot_close_a_session(self):
        response = self.kitchen_api.post(f"/api/v1/restaurant/sessions/{self.session.id}/close/", {}, format="json")
        self.assertEqual(response.status_code, 403)


class BillRequestTests(BillingBase):
    def request(self, origin=None):
        from django.conf import settings

        return self.guest.post(f"/api/v1/public/r/{self.qr.token}/session/bill-request/", {},
                               format="json", HTTP_ORIGIN=origin or settings.CORS_ALLOWED_ORIGINS[0])

    def test_request_after_everything_is_completed_issues_the_bill_at_once(self):
        self.add_order(status="COMPLETED", key="done")
        response = self.request()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Bill.objects.get().status, "ISSUED")
        self.assertEqual(BillRequest.objects.get().status, "PROCESSING")

    def test_request_while_food_is_still_being_prepared_waits_for_staff(self):
        self.add_order(status="PREPARING", key="cooking")
        response = self.request()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertFalse(Bill.objects.exists())
        self.assertEqual(BillRequest.objects.get().status, "PENDING")

    def test_request_with_nothing_ordered_is_refused(self):
        response = self.request()
        self.assertEqual(response.json()["error"]["code"], "NOTHING_TO_BILL")

    def test_second_request_after_the_bill_is_issued_is_refused(self):
        self.add_order(status="COMPLETED", key="done")
        self.request()
        response = self.request()
        self.assertEqual(response.json()["error"]["code"], "BILL_ALREADY_ISSUED")

    def test_request_refused_when_restaurant_turned_it_off(self):
        self.restaurant.bill_request_enabled = False
        self.restaurant.save()
        response = self.request()
        self.assertEqual(response.json()["error"]["code"], "BILL_REQUEST_DISABLED")

    def test_invalid_jump_in_bill_request_is_refused(self):
        req = BillRequest.objects.create(restaurant=self.restaurant, session=self.session)
        response = self.owner_api.post(f"/api/v1/restaurant/bill-requests/{req.id}/status/",
                                       {"to_status": "COMPLETED"}, format="json")
        self.assertEqual(response.status_code, 409)
