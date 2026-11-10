from rest_framework import serializers


class PhoneField(serializers.RegexField):
    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", 16)
        super().__init__(
            r"^\+[1-9]\d{7,14}$",
            error_messages={"invalid": "Enter the phone number in international format, for example +919876543210."},
            **kwargs,
        )


class CodeField(serializers.RegexField):
    def __init__(self, **kwargs):
        super().__init__(r"^\d{6}$", error_messages={"invalid": "Enter the 6-digit code."}, **kwargs)


class RegisterOwnerSerializer(serializers.Serializer):
    phone = PhoneField()
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, min_length=10, max_length=128, trim_whitespace=False)
    restaurant_name = serializers.CharField(max_length=120)
    restaurant_description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")


class ResendSerializer(serializers.Serializer):
    phone = PhoneField()
    channel = serializers.ChoiceField(choices=["SMS", "EMAIL"])


class VerifyPhoneSerializer(serializers.Serializer):
    phone = PhoneField()
    code = CodeField()
    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=128, trim_whitespace=False
    )


class VerifyEmailSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    code = CodeField()


class LoginSerializer(serializers.Serializer):
    phone = PhoneField()
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)
