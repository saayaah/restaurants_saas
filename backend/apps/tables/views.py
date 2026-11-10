from django.db import IntegrityError, transaction
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.restaurants.base import OwnerAPIView, get_for_restaurant

from . import services
from .models import Table
from .serializers import TableWriteSerializer


def _table(table):
    return {"id": str(table.id), "number": table.number, "is_active": table.is_active}


class TableListCreateView(OwnerAPIView):
    def get(self, request):
        return Response([_table(t) for t in Table.objects.filter(restaurant=self.restaurant)])

    def post(self, request):
        data = TableWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        number = services.normalise_table_number(data.validated_data["number"])
        if not number:
            raise ServiceError("INVALID_TABLE_NUMBER", "Enter a table number.", 422)
        try:
            with transaction.atomic():
                services.ensure_table_number_free(restaurant=self.restaurant, number=number)
                table = Table.objects.create(
                    restaurant=self.restaurant, number=number, is_active=data.validated_data["is_active"]
                )
        except IntegrityError:
            raise ServiceError("DUPLICATE_TABLE_NUMBER", "Another active table already uses this number.", 409)
        return Response(_table(table), status=201)


class TableDetailView(OwnerAPIView):
    def patch(self, request, pk):
        table = get_for_restaurant(Table.objects.all(), self.restaurant, pk)
        data = TableWriteSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        new_number = table.number
        if "number" in data.validated_data:
            new_number = services.normalise_table_number(data.validated_data["number"])
            if not new_number:
                raise ServiceError("INVALID_TABLE_NUMBER", "Enter a table number.", 422)
        new_active = data.validated_data.get("is_active", table.is_active)
        try:
            with transaction.atomic():
                if new_active:
                    services.ensure_table_number_free(
                        restaurant=self.restaurant, number=new_number, exclude_pk=table.pk
                    )
                table.number = new_number
                table.is_active = new_active
                table.save(update_fields=["number", "is_active", "updated_at"])
        except IntegrityError:
            raise ServiceError("DUPLICATE_TABLE_NUMBER", "Another active table already uses this number.", 409)
        return Response(_table(table))


class QRView(OwnerAPIView):
    def get(self, request):
        qr = services.ensure_active_qr(restaurant=self.restaurant)
        return Response({"token": qr.token, "path": f"/r/{qr.token}", "created_at": qr.created_at})


class QRRegenerateView(OwnerAPIView):
    def post(self, request):
        qr = services.regenerate_qr(restaurant=self.restaurant, actor=request.user)
        return Response({"token": qr.token, "path": f"/r/{qr.token}", "created_at": qr.created_at})
