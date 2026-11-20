from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.restaurants.branding import contrast, text_on
from apps.restaurants.models import Restaurant, RestaurantMembership
from apps.tables.services import ensure_active_qr


class BrandingTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Brand", status="PENDING_APPROVAL", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = User.objects.create_user(phone="+919000001201", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.owner, restaurant=self.restaurant, role="OWNER")
        self.client.force_authenticate(self.owner)

    def test_defaults_are_returned_before_any_choice(self):
        response = self.client.get("/api/v1/restaurant/branding/")
        self.assertEqual(response.json()["template"], "CLASSIC")
        self.assertFalse(response.json()["setup_done"])

    def test_owner_can_save_readable_colours_even_while_pending(self):
        response = self.client.patch("/api/v1/restaurant/branding/",
                                     {"primary": "#B45309", "title": "#111827", "setup_done": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["primary"], "#B45309")
        self.assertTrue(response.json()["setup_done"])

    def test_hard_to_read_title_is_refused_with_a_clear_message(self):
        response = self.client.patch("/api/v1/restaurant/branding/", {"title": "#F5F5F5"}, format="json")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "LOW_CONTRAST")

    def test_dark_mode_is_checked_against_dark_background(self):
        response = self.client.patch("/api/v1/restaurant/branding/", {"dark_mode": "DARK"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "LOW_CONTRAST")

    def test_invalid_colour_format_is_refused(self):
        response = self.client.patch("/api/v1/restaurant/branding/", {"primary": "red"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "INVALID_COLOUR")

    def test_button_text_is_chosen_to_read_on_the_button(self):
        self.assertEqual(text_on("#0F172A"), "#FFFFFF")
        self.assertEqual(text_on("#FDE047"), "#000000")
        self.assertGreater(contrast("#FFFFFF", "#0F172A"), 4.5)

    def test_guest_menu_carries_the_branding(self):
        self.client.patch("/api/v1/restaurant/branding/", {"primary": "#B45309"}, format="json")
        self.restaurant.refresh_from_db()   # load the saved branding before changing the status
        self.restaurant.status = "ACTIVE"
        self.restaurant.save()
        qr = ensure_active_qr(restaurant=self.restaurant)
        from rest_framework.test import APIClient

        guest = APIClient()
        data = guest.get(f"/api/v1/public/r/{qr.token}/menu/").json()
        self.assertEqual(data["restaurant"]["branding"]["primary"], "#B45309")
        self.assertIn(data["restaurant"]["branding"]["primary_text"], ["#000000", "#FFFFFF"])


class FrameDesignTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Design", status="PENDING_APPROVAL", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = User.objects.create_user(phone="+919000001421", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.owner, restaurant=self.restaurant, role="OWNER")
        self.client.force_authenticate(self.owner)

    def test_each_frame_style_font_and_size_can_be_saved(self):
        for style in ["CLASSIC", "ROUNDED", "DOUBLE", "RIBBON", "CORNERS"]:
            response = self.client.patch("/api/v1/restaurant/branding/", {"frame_style": style}, format="json")
            self.assertEqual(response.status_code, 200, style)
            self.assertEqual(response.json()["frame_style"], style)
        response = self.client.patch("/api/v1/restaurant/branding/",
                                     {"frame_font": "SERIF", "header_size": "LARGE", "frame_accent": "#1D4ED8"},
                                     format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["frame_font"], "SERIF")

    def test_unknown_style_is_refused(self):
        response = self.client.patch("/api/v1/restaurant/branding/", {"frame_style": "NEON"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "INVALID_CHOICE")

    def test_accent_too_close_to_the_background_is_refused(self):
        response = self.client.patch("/api/v1/restaurant/branding/", {"frame_accent": "#FEFEFE"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "LOW_ACCENT_CONTRAST")
