from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User

from .models import Organization, Restaurant, RestaurantMembership

PASSWORD = "Sturdy-Passw0rd!"


def make_user(phone):
    return User.objects.create_user(phone=phone, password=PASSWORD)


def client_for(user, branch=None):
    client = APIClient()
    client.force_authenticate(user)
    if branch is not None:
        client.credentials(HTTP_X_RESTAURANT_ID=str(branch.id))
    return client


class BranchAccessTests(APITestCase):
    def setUp(self):
        self.org_owner = make_user("+919000004001")
        self.org = Organization.objects.create(name="MAN.KO Resto Cafe", owner=self.org_owner)
        RestaurantMembership.objects.create(user=self.org_owner, organization=self.org, role="ORG_OWNER")
        self.branch_a = Restaurant.objects.create(name="MAN.KO A", organization=self.org, status="ACTIVE",
                                                  accepts_orders=True, enabled_modes=["dine_in"])
        self.branch_b = Restaurant.objects.create(name="MAN.KO B", organization=self.org, status="ACTIVE",
                                                  accepts_orders=True, enabled_modes=["dine_in"])
        other_org = Organization.objects.create(name="Other", owner=make_user("+919000004002"))
        self.branch_c = Restaurant.objects.create(name="Other C", organization=other_org, status="ACTIVE",
                                                  accepts_orders=True, enabled_modes=["dine_in"])
        self.manager = make_user("+919000004003")
        RestaurantMembership.objects.create(user=self.manager, restaurant=self.branch_a, role="BRANCH_MANAGER")

        self.solo_owner = make_user("+919000004004")
        self.solo = Restaurant.objects.create(name="Solo", status="ACTIVE", accepts_orders=True,
                                              enabled_modes=["dine_in"])
        RestaurantMembership.objects.create(user=self.solo_owner, restaurant=self.solo, role="OWNER")

        self.kitchen = make_user("+919000004005")
        RestaurantMembership.objects.create(user=self.kitchen, restaurant=self.branch_a, role="KITCHEN")

    def test_organization_owner_reaches_every_branch_of_the_organization(self):
        for branch in (self.branch_a, self.branch_b):
            response = client_for(self.org_owner, branch).get("/api/v1/restaurant/profile/")
            self.assertEqual(response.status_code, 200, response.content)
            self.assertIn(branch.name, response.content.decode())

    def test_organization_owner_cannot_reach_another_organizations_branch(self):
        response = client_for(self.org_owner, self.branch_c).get("/api/v1/restaurant/profile/")
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_organization_owner_without_a_branch_is_asked_to_choose(self):
        response = client_for(self.org_owner).get("/api/v1/restaurant/profile/")
        self.assertEqual(response.json()["error"]["code"], "BRANCH_REQUIRED")

    def test_branch_manager_reaches_only_the_assigned_branch(self):
        self.assertEqual(client_for(self.manager, self.branch_a).get("/api/v1/restaurant/profile/").status_code, 200)
        response = client_for(self.manager, self.branch_b).get("/api/v1/restaurant/profile/")
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_branch_manager_cannot_manage_branches_or_managers(self):
        self.assertEqual(client_for(self.manager).get("/api/v1/organization/branches/").status_code, 403)
        self.assertEqual(client_for(self.manager).get("/api/v1/organization/managers/").status_code, 403)

    def test_independent_owner_reaches_only_their_own_restaurant(self):
        self.assertEqual(client_for(self.solo_owner, self.solo).get("/api/v1/restaurant/profile/").status_code, 200)
        response = client_for(self.solo_owner, self.branch_a).get("/api/v1/restaurant/profile/")
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")

    def test_kitchen_staff_cannot_use_owner_pages(self):
        self.assertEqual(client_for(self.kitchen).get("/api/v1/restaurant/profile/").status_code, 403)

    def test_organization_owner_assigns_a_manager_who_can_then_open_that_branch(self):
        newcomer = make_user("+919000004006")
        response = client_for(self.org_owner).post("/api/v1/organization/managers/",
                                                   {"phone": "+919000004006", "restaurant_id": str(self.branch_b.id)},
                                                   format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(client_for(newcomer, self.branch_b).get("/api/v1/restaurant/profile/").status_code, 200)

    def test_deactivated_manager_is_refused(self):
        membership = RestaurantMembership.objects.get(user=self.manager, restaurant=self.branch_a)
        response = client_for(self.org_owner).post(f"/api/v1/organization/managers/{membership.id}/deactivate/")
        self.assertEqual(response.status_code, 200, response.content)
        response = client_for(self.manager, self.branch_a).get("/api/v1/restaurant/profile/")
        self.assertEqual(response.json()["error"]["code"], "NOT_FOUND")
