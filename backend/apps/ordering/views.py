from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.views import ServiceAwareAPIView
from apps.menu.serializers import paise_to_rupees
from apps.restaurants.services import is_accepting_orders
from apps.tables.services import resolve_token
from apps.core.errors import ServiceError

from .pricing import price_cart
from .serializers import CartSerializer


class PublicAPIView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []


class CartValidateView(PublicAPIView):
    """Prices a cart on the server. Nothing is saved and no session is needed."""

    def post(self, request, token):
        qr = resolve_token(token)
        if qr is None:
            raise ServiceError("NOT_FOUND", "This link is not valid.", 404)
        restaurant = qr.restaurant
        data = CartSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        priced, subtotal = price_cart(restaurant=restaurant, lines=data.validated_data["items"])
        return Response({
            "accepting_orders": is_accepting_orders(restaurant),
            "subtotal": paise_to_rupees(subtotal),
            "total": paise_to_rupees(subtotal),
            "lines": [
                {
                    "menu_item_id": str(line.item.id),
                    "name": line.item.name,
                    "quantity": line.quantity,
                    "unit_price": paise_to_rupees(line.unit_paise),
                    "line_total": paise_to_rupees(line.line_paise),
                    "options": [o.option.name for o in line.options],
                }
                for line in priced
            ],
        })
