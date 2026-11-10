from rest_framework import serializers

from apps.accounts.serializers import PhoneField


class StaffCreateSerializer(serializers.Serializer):
    phone = PhoneField()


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
