from django.db import migrations


def create_organizations(apps, schema_editor):
    """Give every existing independent restaurant its own organization, named after it.
    Only the link on the restaurant is set. No order, bill, payment, ledger or customer row is touched."""
    Restaurant = apps.get_model("restaurants", "Restaurant")
    Organization = apps.get_model("restaurants", "Organization")
    RestaurantMembership = apps.get_model("restaurants", "RestaurantMembership")

    for restaurant in Restaurant.objects.filter(organization__isnull=True).order_by("created_at"):
        owner_id = (
            RestaurantMembership.objects.filter(restaurant=restaurant, role="OWNER")
            .values_list("user_id", flat=True)
            .first()
        )
        organization = Organization.objects.create(name=restaurant.name, owner_id=owner_id)
        # update() does not change updated_at, so only the link is recorded.
        Restaurant.objects.filter(pk=restaurant.pk).update(organization=organization)


def unlink_organizations(apps, schema_editor):
    """Undo: remove the links, then delete organizations that no longer hold any branch or member."""
    Restaurant = apps.get_model("restaurants", "Restaurant")
    Organization = apps.get_model("restaurants", "Organization")

    Restaurant.objects.update(organization=None)
    Organization.objects.filter(branches__isnull=True, memberships__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("restaurants", "0004_multi_branch_schema"),
    ]

    operations = [
        migrations.RunPython(create_organizations, unlink_organizations),
    ]
