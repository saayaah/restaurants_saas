import io

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.menu.models import Category, MenuItem
from apps.restaurants.models import Restaurant, RestaurantMembership


def png_bytes(size=(40, 40)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (200, 120, 40)).save(buffer, "PNG")
    return buffer.getvalue()


class ImageTests(APITestCase):
    def setUp(self):
        self.restaurant = Restaurant.objects.create(name="Pictures", status="ACTIVE", accepts_orders=True,
                                                    enabled_modes=["dine_in"])
        self.owner = User.objects.create_user(phone="+919000002001", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=self.owner, restaurant=self.restaurant, role="OWNER")
        self.api = APIClient()
        self.api.force_authenticate(self.owner)
        category = Category.objects.create(restaurant=self.restaurant, name="Mains")
        self.item = MenuItem.objects.create(restaurant=self.restaurant, category=category, name="Dosa", price_paise=12000)

    def upload(self, data, kind, content_type="image/png", name="pic.png", item_id=None):
        payload = {"kind": kind, "file": SimpleUploadedFile(name, data, content_type=content_type)}
        if item_id:
            payload["item_id"] = str(item_id)
        return self.api.post("/api/v1/restaurant/images/", payload, format="multipart")

    def test_owner_sets_a_logo_and_it_appears_on_the_look(self):
        response = self.upload(png_bytes(), "LOGO")
        self.assertEqual(response.status_code, 201, response.content)
        look = self.api.get("/api/v1/restaurant/branding/").json()
        self.assertIsNone(look.get("logo_url"))
        public = self.client.get(response.json()["url"])
        self.assertEqual(public.status_code, 200)
        self.assertEqual(public["Content-Type"], "image/png")

    def test_a_dish_photo_shows_on_the_guest_menu(self):
        response = self.upload(png_bytes(), "ITEM", item_id=self.item.id)
        self.assertEqual(response.status_code, 201, response.content)
        self.item.refresh_from_db()
        self.assertIsNotNone(self.item.image_id)
        self.assertEqual(self.client.get(response.json()["url"])["Content-Type"], "image/jpeg")

    def test_a_text_file_is_refused(self):
        response = self.upload(b"not a picture at all", "LOGO", content_type="image/png")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "IMAGE_INVALID")

    def test_a_picture_over_two_megabytes_is_refused(self):
        response = self.upload(b"x" * (2 * 1024 * 1024 + 1), "BACKGROUND")
        self.assertEqual(response.json()["error"]["code"], "IMAGE_TOO_LARGE")

    def test_kitchen_staff_cannot_upload(self):
        staff = User.objects.create_user(phone="+919000002002", password="Sturdy-Passw0rd!")
        RestaurantMembership.objects.create(user=staff, restaurant=self.restaurant, role="KITCHEN")
        api = APIClient()
        api.force_authenticate(staff)
        response = api.post("/api/v1/restaurant/images/", {
            "kind": "LOGO", "file": SimpleUploadedFile("p.png", png_bytes(), content_type="image/png"),
        }, format="multipart")
        self.assertEqual(response.status_code, 403)

    def test_metadata_is_removed_when_the_picture_is_saved_again(self):
        from apps.core.images import process_image

        buffer = io.BytesIO()
        image = Image.new("RGB", (60, 60), (10, 20, 30))
        exif = Image.Exif()
        exif[0x010F] = "Camera Maker"
        image.save(buffer, "JPEG", exif=exif)
        data, _ = process_image(SimpleUploadedFile("c.jpg", buffer.getvalue(), content_type="image/jpeg"), "ITEM")
        self.assertNotIn(b"Camera Maker", data)
