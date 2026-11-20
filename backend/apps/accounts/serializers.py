from rest_framework import serializers

from apps.restaurants.locations import COUNTRIES, INDIAN_STATES


class PhoneField(serializers.RegexField):
    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", 16)
        super().__init__(
            r"^\+91[6-9]\d{9}$",
            error_messages={"invalid": "Enter a valid Indian mobile number: 10 digits starting with 6, 7, 8 or 9."},
            **kwargs,
        )


class CodeField(serializers.RegexField):
    def __init__(self, **kwargs):
        super().__init__(r"^\d{6}$", error_messages={"invalid": "Enter the 6-digit code."}, **kwargs)


class RegisterOwnerSerializer(serializers.Serializer):
    owner_name = serializers.CharField(max_length=120)
    phone = PhoneField()
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, min_length=8, max_length=128, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=128, trim_whitespace=False)
    restaurant_name = serializers.CharField(max_length=120)
    licence_id = serializers.RegexField(
        r"^[A-Za-z0-9/\-]{5,30}$",
        error_messages={"invalid": "Enter the licence ID as printed on your licence (5 to 30 letters, numbers, / or -)."},
    )
    restaurant_description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    pincode = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "Enter a 6-digit pincode."})
    city = serializers.CharField(max_length=80)
    state = serializers.ChoiceField(choices=INDIAN_STATES)
    country = serializers.ChoiceField(choices=COUNTRIES, default="India")

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "The two passwords do not match."})
        del attrs["confirm_password"]
        return attrs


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


class SignupEmailSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    phone = PhoneField()
