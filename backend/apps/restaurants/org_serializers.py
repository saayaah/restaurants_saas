from rest_framework import serializers

from apps.accounts.serializers import PhoneField

from .locations import COUNTRIES, INDIAN_STATES

PINCODE_ERROR = {"invalid": "Enter a 6-digit pincode."}


class OrganizationCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    owner_phone = PhoneField()


class OrganizationUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)


class BranchCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=80)
    state = serializers.ChoiceField(choices=INDIAN_STATES)
    pincode = serializers.RegexField(r"^\d{6}$", error_messages=PINCODE_ERROR)
    country = serializers.ChoiceField(choices=COUNTRIES, default="India")


class BranchUpdateSerializer(serializers.Serializer):
    # The licence ID is not editable here: it is the branch's legal identity.
    name = serializers.CharField(max_length=120, required=False)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    city = serializers.CharField(max_length=80, required=False)
    state = serializers.ChoiceField(choices=INDIAN_STATES, required=False)
    pincode = serializers.RegexField(r"^\d{6}$", error_messages=PINCODE_ERROR, required=False)
    country = serializers.ChoiceField(choices=COUNTRIES, required=False)


class LinkBranchSerializer(serializers.Serializer):
    restaurant_id = serializers.UUIDField()


class ManagerAssignSerializer(serializers.Serializer):
    phone = PhoneField()
    restaurant_id = serializers.UUIDField()
