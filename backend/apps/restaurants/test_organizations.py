from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User

from .models import Organization, Restaurant, RestaurantMembership

PASSWORD = "Sturdy-Passw0rd!"
OWNER_PHONE = "+919000003001"
BRANCH = {"name": "MAN.KO Restaurant A", "city": "Mangaluru", "state": "Karnataka", "pincode": "575001"}


def make_user(phone, admin=False):
    user = User.objects.create_user(phone=phone, password=PASSWORD)
    if admin:
        user.is_platform_admin = True
        user.save()
    return user


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


class OrganizationTests(APITestCase):
    def setUp(self):
        self.admin = make_user("+919000003000", admin=True)
        self.owner = make_user(OWNER_PHONE)
        self.org = Organization.objects.create(name="MAN.KO Resto Cafe", owner=self.owner)
        RestaurantMembership.objects.create(user=self.owner, organization=self.org, role="ORG_OWNER")
        self.admin_api = client_for(self.admin)
        self.org_api = client_for(self.owner)

    def make_branch(self, organization, name="Branch"):
        return Restaurant.objects.create(name=name, organization=organization, status="ACTIVE",
                                         accepts_orders=True, enabled_modes=["dine_in"])

    def test_super_admin_creates_an_organization_for_an_existing_owner(self):
        other = make_user("+919000003002")
        response = self.admin_api.post("/api/v1/admin/organizations/",
                                       {"name": "New Chain", "owner_phone": "+919000003002"}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertTrue(RestaurantMembership.objects.filter(user=other, role="ORG_OWNER").exists())

    def test_unknown_owner_phone_is_refused(self):
        response = self.admin_api.post("/api/v1/admin/organizations/",
                                       {"name": "Ghost", "owner_phone": "+919000003999"}, format="json")
        self.assertEqual(response.json()["error"]["code"], "OWNER_NOT_FOUND")

    def test_only_super_admin_can_create_organizations(self):
        response = self.org_api.post("/api/v1/admin/organizations/",
                                     {"name": "Nope", "owner_phone": OWNER_PHONE}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_organization_owner_adds_a_branch_waiting_for_approval(self):
        response = self.org_api.post("/api/v1/organization/branches/", BRANCH, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        branch = Restaurant.objects.get(name="MAN.KO Restaurant A")
        self.assertEqual(branch.organization, self.org)
        self.assertEqual(branch.status, "PENDING_APPROVAL")

    def test_branch_list_shows_only_this_organizations_branches(self):
        self.make_branch(self.org, "Ours")
        other_org = Organization.objects.create(name="Other", owner=make_user("+919000003003"))
        self.make_branch(other_org, "Theirs")
        names = [b["name"] for b in self.org_api.get("/api/v1/organization/branches/").json()["branches"]]
        self.assertEqual(names, ["Ours"])

    def test_organization_owner_cannot_change_another_organizations_branch(self):
        other_org = Organization.objects.create(name="Other", owner=make_user("+919000003004"))
        theirs = self.make_branch(other_org, "Theirs")
        response = self.org_api.patch(f"/api/v1/organization/branches/{theirs.id}/", {"city": "Hacked"}, format="json")
        self.assertEqual(response.status_code, 404)
        theirs.refresh_from_db()
        self.assertEqual(theirs.city, "")

    def test_pausing_and_resuming_a_branch_changes_order_taking_only(self):
        branch = self.make_branch(self.org, "Ours")
        url = f"/api/v1/organization/branches/{branch.id}/"
        self.org_api.post(url + "deactivate/")
        branch.refresh_from_db()
        self.assertFalse(branch.accepts_orders)
        self.assertEqual(branch.status, "ACTIVE")
        self.org_api.post(url + "activate/")
        branch.refresh_from_db()
        self.assertTrue(branch.accepts_orders)

    def test_independent_owner_cannot_use_organization_endpoints(self):
        solo_owner = make_user("+919000003005")
        solo = Restaurant.objects.create(name="Solo", status="ACTIVE", accepts_orders=True,
                                         enabled_modes=["dine_in"])
        RestaurantMembership.objects.create(user=solo_owner, restaurant=solo, role="OWNER")
        response = client_for(solo_owner).get("/api/v1/organization/")
        self.assertEqual(response.status_code, 403)

    def test_super_admin_links_an_independent_restaurant(self):
        solo = Restaurant.objects.create(name="Solo", status="ACTIVE", accepts_orders=True,
                                         enabled_modes=["dine_in"])
        response = self.admin_api.post(f"/api/v1/admin/organizations/{self.org.id}/branches/",
                                       {"restaurant_id": str(solo.id)}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        solo.refresh_from_db()
        self.assertEqual(solo.organization, self.org)

    def test_restaurant_in_another_organization_cannot_be_linked(self):
        other_org = Organization.objects.create(name="Other", owner=make_user("+919000003006"))
        branch = self.make_branch(other_org, "Theirs")
        response = self.admin_api.post(f"/api/v1/admin/organizations/{self.org.id}/branches/",
                                       {"restaurant_id": str(branch.id)}, format="json")
        self.assertEqual(response.json()["error"]["code"], "ALREADY_IN_ORGANIZATION")

    def test_organization_owner_renames_the_organization(self):
        response = self.org_api.patch("/api/v1/organization/", {"name": "MAN.KO Group"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.org.refresh_from_db()
        self.assertEqual(self.org.name, "MAN.KO Group")
