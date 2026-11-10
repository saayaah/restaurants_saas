from decimal import Decimal

from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.models import RestaurantQR
from apps.tables.services import ensure_active_qr

from .models import Category, MenuItem, ModifierGroup, ModifierOption


def make_owner(phone, name, status=Restaurant.Status.ACTIVE):
    user = User.objects.create_user(phone=phone, password="Sturdy-Passw0rd!", email=f"{phone[-4:]}@example.com")
    user.phone_verified_at = user.email_verified_at = user.created_at
    user.save()
    restaurant = Restaurant.objects.create(name=name, status=status)
    RestaurantMembership.objects.create(user=user, restaurant=restaurant, role=RestaurantMembership.Role.OWNER)
    return user, restaurant


class MenuSetupTests(APITestCase):
    def setUp(self):
        self.owner, self.restaurant = make_owner("+919000000201", "Menu Cafe")
        self.client.force_authenticate(self.owner)

    def test_owner_creates_category_and_item_with_price_stored_in_paise(self):
        category = self.client.post("/api/v1/restaurant/categories/", {"name": "Mains"}, format="json")
        self.assertEqual(category.status_code, 201)
        response = self.client.post(
            "/api/v1/restaurant/items/",
            {"category_id": category.json()["id"], "name": "Biryani", "price_rupees": "180.50"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["price"], "180.50")
        self.assertEqual(MenuItem.objects.get().price_paise, 18050)

    def test_price_must_be_positive_and_within_limit(self):
        category = Category.objects.create(restaurant=self.restaurant, name="A")
        for bad in ["0", "-5", "60000"]:
            response = self.client.post(
                "/api/v1/restaurant/items/",
                {"category_id": str(category.id), "name": "X", "price_rupees": bad},
                format="json",
            )
            self.assertEqual(response.status_code, 400, bad)

    def test_duplicate_category_name_is_refused(self):
        Category.objects.create(restaurant=self.restaurant, name="Drinks")
        response = self.client.post("/api/v1/restaurant/categories/", {"name": "drinks"}, format="json")
        self.assertEqual(response.status_code, 409)

    def test_modifier_min_cannot_exceed_max(self):
        category = Category.objects.create(restaurant=self.restaurant, name="A")
        item = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="X", price_paise=100)
        response = self.client.post(
            f"/api/v1/restaurant/items/{item.id}/modifier-groups/",
            {"name": "Spice", "min_select": 3, "max_select": 1},
            format="json",
        )
        self.assertEqual(response.status_code, 422)

    def test_modifier_group_and_option_are_created(self):
        category = Category.objects.create(restaurant=self.restaurant, name="A")
        item = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="X", price_paise=100)
        group = self.client.post(
            f"/api/v1/restaurant/items/{item.id}/modifier-groups/",
            {"name": "Extras", "min_select": 0, "max_select": 2},
            format="json",
        ).json()
        option = self.client.post(
            f"/api/v1/restaurant/modifier-groups/{group['id']}/options/",
            {"name": "Cheese", "extra_price_rupees": "20"},
            format="json",
        )
        self.assertEqual(option.status_code, 201)
        self.assertEqual(ModifierOption.objects.get().extra_price_paise, 2000)
        self.assertEqual(ModifierGroup.objects.get().options.count(), 1)

    def test_pending_restaurant_can_set_up_its_menu(self):
        self.restaurant.status = Restaurant.Status.PENDING_APPROVAL
        self.restaurant.save()
        response = self.client.post("/api/v1/restaurant/categories/", {"name": "Starters"}, format="json")
        self.assertEqual(response.status_code, 201)


class TenantIsolationMenuTests(APITestCase):
    def setUp(self):
        self.owner_a, self.restaurant_a = make_owner("+919000000211", "Alpha")
        self.owner_b, self.restaurant_b = make_owner("+919000000212", "Bravo")
        self.category_b = Category.objects.create(restaurant=self.restaurant_b, name="B mains")
        self.item_b = MenuItem.objects.create(
            restaurant=self.restaurant_b, category=self.category_b, name="B item", price_paise=500
        )

    def test_owner_cannot_edit_another_restaurants_item(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.patch(
            f"/api/v1/restaurant/items/{self.item_b.id}/", {"price_rupees": "1.00"}, format="json"
        )
        self.assertEqual(response.status_code, 404)
        self.item_b.refresh_from_db()
        self.assertEqual(self.item_b.price_paise, 500)

    def test_owner_cannot_add_item_under_another_restaurants_category(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.post(
            "/api/v1/restaurant/items/",
            {"category_id": str(self.category_b.id), "name": "Sneaky", "price_rupees": "10"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(MenuItem.objects.filter(name="Sneaky").exists())

    def test_item_list_shows_only_own_restaurant(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.get("/api/v1/restaurant/items/")
        self.assertEqual(response.json(), [])

    def test_owner_cannot_change_another_restaurants_modifier(self):
        group = ModifierGroup.objects.create(menu_item=self.item_b, name="G")
        self.client.force_authenticate(self.owner_a)
        response = self.client.patch(
            f"/api/v1/restaurant/modifier-groups/{group.id}/", {"name": "Hacked"}, format="json"
        )
        self.assertEqual(response.status_code, 404)
        group.refresh_from_db()
        self.assertEqual(group.name, "G")


class PublicMenuTests(APITestCase):
    def setUp(self):
        self.owner, self.restaurant = make_owner("+919000000221", "Public Cafe")
        category = Category.objects.create(restaurant=self.restaurant, name="Mains")
        self.visible = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="Visible", price_paise=1000)
        MenuItem.objects.create(
            restaurant=self.restaurant, category=category, name="Hidden", price_paise=1000, is_active=False
        )
        hidden_category = Category.objects.create(restaurant=self.restaurant, name="Old", is_active=False)
        MenuItem.objects.create(restaurant=self.restaurant, category=hidden_category, name="Gone", price_paise=900)
        self.qr = ensure_active_qr(restaurant=self.restaurant)

    def test_public_menu_shows_only_active_items_and_categories(self):
        response = self.client.get(f"/api/v1/public/r/{self.qr.token}/menu/")
        self.assertEqual(response.status_code, 200)
        names = [i["name"] for c in response.json()["categories"] for i in c["items"]]
        self.assertEqual(names, ["Visible"])
        self.assertEqual(response.json()["categories"][0]["items"][0]["price"], "10.00")

    def test_unknown_token_is_refused(self):
        response = self.client.get("/api/v1/public/r/not-a-real-token/menu/")
        self.assertEqual(response.status_code, 404)

    def test_pending_restaurant_menu_is_visible_but_not_accepting_orders(self):
        self.restaurant.status = Restaurant.Status.PENDING_APPROVAL
        self.restaurant.save()
        response = self.client.get(f"/api/v1/public/r/{self.qr.token}/menu/")
        self.assertFalse(response.json()["restaurant"]["accepting_orders"])

    def test_public_menu_never_exposes_owner_or_commission_fields(self):
        response = self.client.get(f"/api/v1/public/r/{self.qr.token}/menu/")
        content = response.content.decode()
        self.assertNotIn("phone", content)
        self.assertNotIn("commission", content)
