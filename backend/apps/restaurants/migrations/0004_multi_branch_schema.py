import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    """Structure only: organizations, branch links, organization-owner and branch-manager roles, and their rules.
    No existing row is changed or removed."""

    dependencies = [
        ("accounts", "0003_user_full_name_alter_otpchallenge_purpose"),
        ("restaurants", "0003_restaurant_city_restaurant_country_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=120)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "owner",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="owned_organizations",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
        migrations.AddField(
            model_name="restaurant",
            name="organization",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="branches",
                to="restaurants.organization",
            ),
        ),
        migrations.AlterField(
            model_name="restaurantmembership",
            name="restaurant",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="memberships",
                to="restaurants.restaurant",
            ),
        ),
        migrations.AddField(
            model_name="restaurantmembership",
            name="organization",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="memberships",
                to="restaurants.organization",
            ),
        ),
        migrations.AlterField(
            model_name="restaurantmembership",
            name="role",
            field=models.CharField(
                choices=[
                    ("OWNER", "Owner"),
                    ("KITCHEN", "Kitchen"),
                    ("ORG_OWNER", "Organization owner"),
                    ("BRANCH_MANAGER", "Branch manager"),
                ],
                max_length=16,
            ),
        ),
        migrations.AddConstraint(
            model_name="restaurantmembership",
            constraint=models.UniqueConstraint(
                condition=Q(("role", "ORG_OWNER")),
                fields=("organization",),
                name="one_org_owner_per_organization",
            ),
        ),
        migrations.AddConstraint(
            model_name="restaurantmembership",
            constraint=models.CheckConstraint(
                condition=(
                    Q(("role", "ORG_OWNER"), ("restaurant__isnull", True), ("organization__isnull", False))
                    | (~Q(("role", "ORG_OWNER")) & Q(("restaurant__isnull", False)))
                ),
                name="membership_role_scope",
            ),
        ),
    ]
