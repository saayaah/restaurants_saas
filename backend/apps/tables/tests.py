from rest_framework.test import APITestCase

from apps.menu.tests import make_owner
from apps.restaurants.models import Restaurant
from apps.tables.models import RestaurantQR, Table
from apps.tables.services import ensure_active_qr


class TableTests(APITestCase):
    def setUp(self):
        self.owner, self.restaurant = make_owner("+919000000301", "Table Cafe")
        self.client.force_authenticate(self.owner)

    def test_owner_adds_tables_and_numbers_are_normalised(self):
        response = self.client.post("/api/v1/restaurant/tables/", {"number": " a1 "}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["number"], "A1")

    def test_duplicate_active_number_is_refused(self):
        self.client.post("/api/v1/restaurant/tables/", {"number": "5"}, format="json")
        response = self.client.post("/api/v1/restaurant/tables/", {"number": "5"}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Table.objects.filter(restaurant=self.restaurant, is_active=True).count(), 1)

    def test_deactivated_number_can_be_reused(self):
        created = self.client.post("/api/v1/restaurant/tables/", {"number": "7"}, format="json").json()
        self.client.patch(f"/api/v1/restaurant/tables/{created['id']}/", {"is_active": False}, format="json")
        response = self.client.post("/api/v1/restaurant/tables/", {"number": "7"}, format="json")
        self.assertEqual(response.status_code, 201)

    def test_reactivating_a_table_checks_for_clashes(self):
        first = self.client.post("/api/v1/restaurant/tables/", {"number": "9"}, format="json").json()
        self.client.patch(f"/api/v1/restaurant/tables/{first['id']}/", {"is_active": False}, format="json")
        self.client.post("/api/v1/restaurant/tables/", {"number": "9"}, format="json")
        response = self.client.patch(f"/api/v1/restaurant/tables/{first['id']}/", {"is_active": True}, format="json")
        self.assertEqual(response.status_code, 409)

    def test_owner_cannot_edit_another_restaurants_table(self):
        other_owner, other = make_owner("+919000000302", "Other")
        table = Table.objects.create(restaurant=other, number="1")
        response = self.client.patch(f"/api/v1/restaurant/tables/{table.id}/", {"number": "2"}, format="json")
        self.assertEqual(response.status_code, 404)


class SharedQRTests(APITestCase):
    def setUp(self):
        self.owner, self.restaurant = make_owner("+919000000311", "QR Cafe")
        self.client.force_authenticate(self.owner)

    def test_qr_is_created_once_and_reused(self):
        first = self.client.get("/api/v1/restaurant/qr/").json()
        second = self.client.get("/api/v1/restaurant/qr/").json()
        self.assertEqual(first["token"], second["token"])
        self.assertEqual(RestaurantQR.objects.filter(restaurant=self.restaurant, is_active=True).count(), 1)

    def test_regenerating_invalidates_the_old_token(self):
        old = self.client.get("/api/v1/restaurant/qr/").json()["token"]
        new = self.client.post("/api/v1/restaurant/qr/regenerate/", {}, format="json").json()["token"]
        self.assertNotEqual(old, new)
        self.assertEqual(self.client.get(f"/api/v1/public/r/{old}/menu/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/public/r/{new}/menu/").status_code, 200)
        self.assertEqual(RestaurantQR.objects.filter(restaurant=self.restaurant, is_active=True).count(), 1)

    def test_each_restaurant_has_its_own_qr(self):
        other_owner, other = make_owner("+919000000312", "Other QR")
        mine = ensure_active_qr(restaurant=self.restaurant).token
        theirs = ensure_active_qr(restaurant=other).token
        self.assertNotEqual(mine, theirs)

    def test_kitchen_cannot_see_qr(self):
        from apps.accounts.models import User
        from apps.restaurants.models import RestaurantMembership

        kitchen = User.objects.create_user(phone="+919000000313", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=kitchen, restaurant=self.restaurant, role="KITCHEN")
        self.client.force_authenticate(kitchen)
        self.assertEqual(self.client.get("/api/v1/restaurant/qr/").status_code, 403)
