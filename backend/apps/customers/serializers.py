from rest_framework import serializers

from apps.accounts.serializers import CodeField, PhoneField


class StartCheckSerializer(serializers.Serializer):
    phone = PhoneField()
    mode = serializers.ChoiceField(choices=["dine_in", "self_service", "delivery"])
    table_number = serializers.CharField(max_length=10, required=False, allow_blank=True, default="")
    table_token = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")


class ConfirmCodeSerializer(serializers.Serializer):
    code = CodeField()
