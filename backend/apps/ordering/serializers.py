from rest_framework import serializers

from .pricing import MAX_QUANTITY


class CartLineSerializer(serializers.Serializer):
    menu_item_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QUANTITY)
    notes = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    option_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list, max_length=20)


class CartSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=["dine_in", "self_service", "delivery"])
    items = CartLineSerializer(many=True, allow_empty=False)


class OrderCreateSerializer(CartSerializer):
    idempotency_key = serializers.CharField(max_length=64)
