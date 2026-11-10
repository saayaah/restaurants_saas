from rest_framework import serializers


class TableWriteSerializer(serializers.Serializer):
    number = serializers.CharField(max_length=10)
    is_active = serializers.BooleanField(required=False, default=True)
