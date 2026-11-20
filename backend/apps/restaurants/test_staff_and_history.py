from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.dining.models import DiningSession
from apps.ordering.models import Order
from apps.restaurants.models import Restaurant, RestaurantMembership

STAFF_PHONE = "+919000001901"
STAFF_PASSWORD = "Kitchen-Pass1!"


def owner_of(restaurant, phone):
    user = User.objects.create_user(phone=phone, password="Sturdy-Passw0rd!")
    RestaurantMembership.objects.create(user=user, restaurant=restaurant, role=RestaurantMembership.Role.OWNER)
    client = APIClient()
    client.force_authenticate(user)
    return client


class StaffManagementTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Kitchen Cafe", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = owner_of(self.restaurant, "+919000001902")
        self.other_restaurant = Restaurant.objects.create(name="Other", status="ACTIVE", accepts_orders=True)
        self.other_owner = owner_of(self.other_restaurant, "+919000001903")

    def add_staff(self, password=STAFF_PASSWORD):
        return self.owner.post("/api/v1/restaurant/staff/", {
            "name": "Ravi Kumar", "phone": STAFF_PHONE, "password": password, "confirm_password": password,
        }, format="json")

    def staff_login(self, password=STAFF_PASSWORD):
        return self.client.post("/api/v1/auth/login/", {"phone": STAFF_PHONE, "password": password}, format="json")

    def test_owner_adds_a_kitchen_member_who_can_sign_in_at_once(self):
        response = self.add_staff()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self.staff_login().status_code, 200)
        self.assertEqual(User.objects.get(phone=STAFF_PHONE).full_name, "Ravi Kumar")

    def test_kitchen_member_cannot_add_staff(self):
        self.add_staff()
        staff = APIClient()
        staff.force_authenticate(User.objects.get(phone=STAFF_PHONE))
        response = staff.post("/api/v1/restaurant/staff/", {
            "name": "X", "phone": "+919000001904", "password": STAFF_PASSWORD, "confirm_password": STAFF_PASSWORD,
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_deactivating_blocks_sign_in_and_reactivating_restores_it(self):
        self.add_staff()
        user = User.objects.get(phone=STAFF_PHONE)
        self.assertEqual(self.owner.post(f"/api/v1/restaurant/staff/{user.id}/status/", {"is_active": False}, format="json").status_code, 200)
        self.assertEqual(self.staff_login().status_code, 401)
        self.assertEqual(self.owner.post(f"/api/v1/restaurant/staff/{user.id}/status/", {"is_active": True}, format="json").status_code, 200)
        self.assertEqual(self.staff_login().status_code, 200)

    def test_owner_resets_a_forgotten_kitchen_password(self):
        self.add_staff()
        user = User.objects.get(phone=STAFF_PHONE)
        response = self.owner.post(f"/api/v1/restaurant/staff/{user.id}/password/",
                                   {"password": "New-Kitchen2!", "confirm_password": "New-Kitchen2!"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.staff_login(STAFF_PASSWORD).status_code, 401)
        self.assertEqual(self.staff_login("New-Kitchen2!").status_code, 200)

    def test_another_restaurants_owner_cannot_change_this_staff(self):
        self.add_staff()
        user = User.objects.get(phone=STAFF_PHONE)
        response = self.other_owner.post(f"/api/v1/restaurant/staff/{user.id}/status/", {"is_active": False}, format="json")
        self.assertEqual(response.status_code, 404)

    def test_weak_first_password_is_refused(self):
        response = self.add_staff(password="12345678")
        self.assertEqual(response.status_code, 422)
        self.assertFalse(User.objects.filter(phone=STAFF_PHONE).exists())


class OrderHistoryTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="History Cafe", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = owner_of(self.restaurant, "+919000001905")
        session = DiningSession.objects.create(restaurant=self.restaurant, identity_hmac=None,
                                               expires_at=timezone.now() + timedelta(hours=1))
        Order.objects.create(restaurant=self.restaurant, dining_session=session, mode="self_service",
                             status="COMPLETED", display_number=1, subtotal_paise=12000, total_paise=12000,
                             idempotency_key="h1")
        Order.objects.create(restaurant=self.restaurant, dining_session=session, mode="self_service",
                             status="REJECTED", display_number=2, subtotal_paise=5000, total_paise=5000,
                             idempotency_key="h2")

    def test_todays_orders_and_revenue_are_summarised(self):
        response = self.owner.get("/api/v1/restaurant/orders/history/")
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data["summary"]["orders"], 2)
        self.assertEqual(data["summary"]["completed"], 1)
        self.assertEqual(data["summary"]["rejected"], 1)
        self.assertEqual(data["summary"]["revenue"], "120.00")
        self.assertEqual(len(data["orders"]), 2)

    def test_a_bad_date_is_refused(self):
        response = self.owner.get("/api/v1/restaurant/orders/history/?date=15-11-2026")
        self.assertEqual(response.status_code, 422)
