from rest_framework import serializers

from apps.accounts.serializers import PhoneField

# Only dine-in is offered for now. Self-service and delivery are switched off (not deleted).
MODE_CHOICES = ["dine_in"]


class StaffCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    phone = PhoneField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "The two passwords do not match."})
        del attrs["confirm_password"]
        return attrs


class StaffPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, min_length=8, max_length=128, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "The two passwords do not match."})
        del attrs["confirm_password"]
        return attrs


class StaffStatusSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()


class ReconsiderationSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=["RECONSIDERATION"])
    subject = serializers.CharField(max_length=200)
    body = serializers.CharField(max_length=4000)


class StatusReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class SupportDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["APPROVE", "REJECT"])
    reason = serializers.CharField(max_length=500, allow_blank=True, default="")
    to_status = serializers.ChoiceField(
        choices=["PENDING_APPROVAL", "ACTIVE"], required=False, allow_null=True, default=None
    )


class ProfileSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, required=False)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True)


class SettingsSerializer(serializers.Serializer):
    enabled_modes = serializers.ListField(
        child=serializers.ChoiceField(choices=MODE_CHOICES), required=False, allow_empty=True
    )
    accepts_orders = serializers.BooleanField(required=False)
    bill_request_enabled = serializers.BooleanField(required=False)

    def validate_enabled_modes(self, value):
        # Remove duplicates but keep the order the owner chose.
        return list(dict.fromkeys(value))
