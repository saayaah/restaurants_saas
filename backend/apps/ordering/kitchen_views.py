"""Kitchen and owner order screens (D-024, D-025). Kitchen users see only what the kitchen needs."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.restaurants.permissions import IsRestaurantStaff

from .models import Order
from .status import change_status, payload_for

OPEN_STATUSES = [Order.Status.RECEIVED, Order.Status.PREPARING, Order.Status.READY]


class StaffAPIView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsRestaurantStaff]

    @property
    def restaurant(self):
        return self.request.membership.restaurant

    @property
    def role(self):
        return self.request.membership.role


class KitchenOrdersView(StaffAPIView):
    def get(self, request):
        orders = (
            Order.objects.filter(restaurant=self.restaurant, status__in=OPEN_STATUSES)
            .select_related("table")
            .prefetch_related("items__modifiers")
            .order_by("created_at")
        )
        return Response([payload_for(o) for o in orders])


class OrderStatusView(StaffAPIView):
    """Move an order one step. The role check and transition table live in ordering.status."""

    def post(self, request, pk):
        to_status = request.data.get("to_status", "")
        reason = request.data.get("reason", "")
        if to_status not in Order.Status.values:
            raise ServiceError("INVALID_STATUS", "Unknown order status.", 422)
        order = change_status(
            restaurant=self.restaurant,
            order_id=pk,
            to_status=to_status,
            actor=request.user,
            role=self.role,
            reason=reason,
        )
        return Response(payload_for(order))
