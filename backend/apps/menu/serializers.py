from decimal import ROUND_HALF_UP, Decimal

from rest_framework import serializers

MAX_PRICE_RUPEES = Decimal("50000")
MAX_EXTRA_RUPEES = Decimal("5000")


def rupees_to_paise(value):
    return int((Decimal(value) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def paise_to_rupees(paise):
    return f"{Decimal(paise) / 100:.2f}"


class CategoryWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    sort_order = serializers.IntegerField(min_value=0, max_value=100000, required=False, default=0)
    is_active = serializers.BooleanField(required=False, default=True)


class MenuItemWriteSerializer(serializers.Serializer):
    category_id = serializers.UUIDField()
    name = serializers.CharField(max_length=120)
    description = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    price_rupees = serializers.DecimalField(
        max_digits=9, decimal_places=2, min_value=Decimal("1"), max_value=MAX_PRICE_RUPEES
    )
    is_available = serializers.BooleanField(required=False, default=True)
    is_active = serializers.BooleanField(required=False, default=True)
    sort_order = serializers.IntegerField(min_value=0, max_value=100000, required=False, default=0)


class MenuItemUpdateSerializer(MenuItemWriteSerializer):
    category_id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=120, required=False)
    price_rupees = serializers.DecimalField(
        max_digits=9, decimal_places=2, min_value=Decimal("1"), max_value=MAX_PRICE_RUPEES, required=False
    )


class ModifierGroupWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=80)
    min_select = serializers.IntegerField(min_value=0, max_value=20, required=False, default=0)
    max_select = serializers.IntegerField(min_value=1, max_value=20, required=False, default=1)
    is_required = serializers.BooleanField(required=False, default=False)
    is_active = serializers.BooleanField(required=False, default=True)


class ModifierGroupUpdateSerializer(ModifierGroupWriteSerializer):
    name = serializers.CharField(max_length=80, required=False)


class ModifierOptionWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=80)
    extra_price_rupees = serializers.DecimalField(
        max_digits=7, decimal_places=2, min_value=Decimal("0"), max_value=MAX_EXTRA_RUPEES,
        required=False, default=Decimal("0"),
    )
    is_available = serializers.BooleanField(required=False, default=True)
    is_active = serializers.BooleanField(required=False, default=True)


class ModifierOptionUpdateSerializer(ModifierOptionWriteSerializer):
    name = serializers.CharField(max_length=80, required=False)
