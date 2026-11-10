from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import PhoneAccessLog, User
from apps.core.models import AuditLog

from .models import Restaurant, RestaurantMembership, RestaurantStatusHistory, SupportRequest

OWNER_A_PHONE = "+919000000101"
OWNER_B_PHONE = "+919000000102"
KITCHEN_PHONE = "+919000000103"
ADMIN_PHONE = "+919000000199"


def make_user(phone, *, admin=False, verified=True):
    user = User.objects.create_user(phone=phone, password="Sturdy-Passw0rd!", email=f"{phone[-4:]}@example.com")
    if verified:
        from django.utils import timezone

        now = timezone.now()
        user.phone_verified_at = now
        user.email_verified_at = now
    user.is_platform_admin = admin
    user.save()
    return user


def make_restaurant(name, status, owner_phone):
    owner = make_user(owner_phone)
    restaurant = Restaurant.objects.create(name=name, status=status)
    RestaurantMembership.objects.create(user=owner, restaurant=restaurant, role=RestaurantMembership.Role.OWNER)
    return owner, restaurant


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class TenantIsolationTests(APITestCase):
    def setUp(self):
        self.owner_a, self.restaurant_a = make_restaurant("Alpha", Restaurant.Status.ACTIVE, OWNER_A_PHONE)
        self.owner_b, self.restaurant_b = make_restaurant("Bravo", Restaurant.Status.ACTIVE, OWNER_B_PHONE)

    def test_owner_sees_only_own_restaurant_even_if_another_id_is_sent(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.get(
            f"/api/v1/restaurant/registration-status/?restaurant_id={self.restaurant_b.id}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Alpha")
        self.assertEqual(response.json()["restaurant_id"], str(self.restaurant_a.id))

    def test_owner_staff_list_contains_only_own_staff(self):
        kitchen = make_user(KITCHEN_PHONE)
        RestaurantMembership.objects.create(
            user=kitchen, restaurant=self.restaurant_b, role=RestaurantMembership.Role.KITCHEN
        )
        self.client.force_authenticate(self.owner_a)
        response = self.client.get("/api/v1/restaurant/staff/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_kitchen_user_cannot_use_owner_endpoints(self):
        kitchen = make_user(KITCHEN_PHONE)
        RestaurantMembership.objects.create(
            user=kitchen, restaurant=self.restaurant_a, role=RestaurantMembership.Role.KITCHEN
        )
        self.client.force_authenticate(kitchen)
        self.assertEqual(self.client.get("/api/v1/restaurant/staff/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/restaurant/registration-status/").status_code, 403)

    def test_owner_cannot_use_admin_endpoints(self):
        self.client.force_authenticate(self.owner_a)
        self.assertEqual(self.client.get("/api/v1/admin/registrations/").status_code, 403)
        response = self.client.post(f"/api/v1/admin/restaurants/{self.restaurant_a.id}/suspend/", {"reason": "x"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_owner_cannot_change_own_restaurant_status(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.post(f"/api/v1/admin/restaurants/{self.restaurant_a.id}/suspend/", {"reason": "x"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.restaurant_a.refresh_from_db()
        self.assertEqual(self.restaurant_a.status, Restaurant.Status.ACTIVE)

    def test_unauthenticated_requests_are_refused(self):
        self.assertEqual(self.client.get("/api/v1/restaurant/staff/").status_code, 401)
        self.assertEqual(self.client.get("/api/v1/admin/registrations/").status_code, 401)


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class RegistrationApprovalTests(APITestCase):
    def setUp(self):
        self.admin = make_user(ADMIN_PHONE, admin=True)
        self.owner, self.restaurant = make_restaurant("Pending Place", Restaurant.Status.PENDING_APPROVAL, OWNER_A_PHONE)

    def test_pending_restaurant_is_approved_by_admin(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/v1/admin/restaurants/{self.restaurant.id}/approve/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.status, Restaurant.Status.ACTIVE)
        self.assertEqual(RestaurantStatusHistory.objects.filter(restaurant=self.restaurant).count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="RESTAURANT_STATUS_CHANGED").exists())

    def test_rejection_requires_a_reason(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/v1/admin/restaurants/{self.restaurant.id}/reject/", {"reason": "  "}, format="json")
        self.assertEqual(response.status_code, 422)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.status, Restaurant.Status.PENDING_APPROVAL)

    def test_invalid_transition_is_refused(self):
        self.restaurant.status = Restaurant.Status.ACTIVE
        self.restaurant.save()
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/v1/admin/restaurants/{self.restaurant.id}/approve/", {}, format="json")
        self.assertEqual(response.status_code, 409)

    def test_rejected_owner_cannot_register_again(self):
        self.restaurant.status = Restaurant.Status.REJECTED
        self.restaurant.save()
        response = self.client.post(
            "/api/v1/auth/register/start/",
            {"phone": OWNER_A_PHONE, "email": "new@example.com", "password": "Sturdy-Passw0rd!", "restaurant_name": "Again"},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Restaurant.objects.count(), 1)

    def test_admin_registration_list_masks_owner_phone(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/v1/admin/registrations/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(OWNER_A_PHONE, response.content.decode())
        self.assertIn("+91******0101", response.content.decode())


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class ReconsiderationTests(APITestCase):
    def setUp(self):
        self.admin = make_user(ADMIN_PHONE, admin=True)
        self.owner, self.restaurant = make_restaurant("Rejected Cafe", Restaurant.Status.REJECTED, OWNER_A_PHONE)
        self.restaurant.rejection_reason = "Incomplete documents"
        self.restaurant.save()

    def test_owner_can_submit_reconsideration_without_creating_a_registration(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/v1/support-requests/",
            {"category": "RECONSIDERATION", "subject": "Documents", "body": "Here is the missing information."},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Restaurant.objects.count(), 1)
        self.assertEqual(SupportRequest.objects.count(), 1)

    def test_approved_reconsideration_updates_existing_restaurant(self):
        self.client.force_authenticate(self.owner)
        self.client.post(
            "/api/v1/support-requests/",
            {"category": "RECONSIDERATION", "subject": "Docs", "body": "Explanation"},
            format="json",
        )
        request_id = SupportRequest.objects.get().id
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            f"/api/v1/admin/support-requests/{request_id}/decision/",
            {"decision": "APPROVE", "reason": "Documents verified", "to_status": "PENDING_APPROVAL"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.status, Restaurant.Status.PENDING_APPROVAL)
        self.assertEqual(Restaurant.objects.count(), 1)
        decided = SupportRequest.objects.get()
        self.assertEqual(decided.decision, SupportRequest.Decision.APPROVED)
        self.assertEqual(decided.decision_reason, "Documents verified")
        self.assertIsNotNone(decided.decided_at)

    def test_reconsideration_refused_when_not_rejected(self):
        self.restaurant.status = Restaurant.Status.ACTIVE
        self.restaurant.save()
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/v1/support-requests/",
            {"category": "RECONSIDERATION", "subject": "x", "body": "y"},
            format="json",
        )
        self.assertEqual(response.status_code, 409)

    def test_only_one_open_reconsideration_at_a_time(self):
        self.client.force_authenticate(self.owner)
        payload = {"category": "RECONSIDERATION", "subject": "x", "body": "y"}
        self.assertEqual(self.client.post("/api/v1/support-requests/", payload, format="json").status_code, 201)
        self.assertEqual(self.client.post("/api/v1/support-requests/", payload, format="json").status_code, 409)


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class OwnerPhoneAccessTests(APITestCase):
    def setUp(self):
        self.admin = make_user(ADMIN_PHONE, admin=True)
        self.owner, self.restaurant = make_restaurant("Logged Place", Restaurant.Status.PENDING_APPROVAL, OWNER_A_PHONE)

    def test_full_phone_is_returned_to_admin_and_every_access_is_logged(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(f"/api/v1/admin/registrations/{self.restaurant.id}/owner-phone/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["phone"], OWNER_A_PHONE)
        log = PhoneAccessLog.objects.get()
        self.assertEqual(log.administrator, self.admin)
        self.assertEqual(log.owner_user, self.owner)
        self.assertEqual(log.restaurant, self.restaurant)
        self.assertTrue(AuditLog.objects.filter(action="OWNER_PHONE_VIEWED", actor=self.admin).exists())

    def test_owner_cannot_read_full_phone_of_any_restaurant(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/admin/registrations/{self.restaurant.id}/owner-phone/")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(PhoneAccessLog.objects.exists())


@override_settings(OTP_SENDER="apps.accounts.delivery.MemorySender")
class StaffAccountTests(APITestCase):
    def setUp(self):
        self.owner, self.restaurant = make_restaurant("Staffed", Restaurant.Status.ACTIVE, OWNER_A_PHONE)

    def test_owner_creates_kitchen_account_that_is_not_yet_verified(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/restaurant/staff/", {"phone": KITCHEN_PHONE}, format="json")
        self.assertEqual(response.status_code, 201)
        staff = User.objects.get(phone=KITCHEN_PHONE)
        self.assertIsNone(staff.phone_verified_at)
        self.assertFalse(staff.has_usable_password())
        membership = RestaurantMembership.objects.get(user=staff)
        self.assertEqual(membership.role, RestaurantMembership.Role.KITCHEN)
        self.assertEqual(membership.restaurant, self.restaurant)


class RestaurantSettingsTests(APITestCase):
    def setUp(self):
        self.owner, self.restaurant = make_restaurant("Settings Cafe", Restaurant.Status.PENDING_APPROVAL, OWNER_A_PHONE)
        self.client.force_authenticate(self.owner)

    def test_owner_can_update_profile_while_pending(self):
        response = self.client.patch(
            "/api/v1/restaurant/profile/", {"description": "Family restaurant"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.description, "Family restaurant")

    def test_settings_store_chosen_modes_without_duplicates(self):
        response = self.client.patch(
            "/api/v1/restaurant/settings/",
            {"enabled_modes": ["dine_in", "self_service", "dine_in"], "bill_request_enabled": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.enabled_modes, ["dine_in", "self_service"])
        self.assertTrue(self.restaurant.bill_request_enabled)

    def test_unknown_mode_is_refused(self):
        response = self.client.patch(
            "/api/v1/restaurant/settings/", {"enabled_modes": ["takeaway"]}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_owner_settings_change_is_audited(self):
        self.client.patch("/api/v1/restaurant/settings/", {"bill_request_enabled": True}, format="json")
        self.assertTrue(AuditLog.objects.filter(action="RESTAURANT_SETTINGS_UPDATED").exists())
