from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.menu.serializers import paise_to_rupees
from apps.restaurants.base import OwnerAPIView

from .models import DiningSession
from .views import session_payload


def _summary(session):
    orders = session.orders.all()
    return {
        "id": str(session.id),
        "table_number": session.table.number if session.table_id else None,
        "status": session.status,
        "opened_at": session.opened_at,
        "expires_at": session.expires_at,
        "order_count": orders.count(),
        "running_total": paise_to_rupees(sum(o.total_paise for o in orders)),
    }


class SessionListView(OwnerAPIView):
    """Read-only list of guest sessions for the owner's restaurant (D-047)."""

    def get(self, request):
        sessions = DiningSession.objects.filter(restaurant=self.restaurant).select_related("table")
        status = request.query_params.get("status")
        if status:
            sessions = sessions.filter(status=status)
        return Response([_summary(s) for s in sessions])


class SessionDetailView(OwnerAPIView):
    def get(self, request, pk):
        session = (
            DiningSession.objects.filter(restaurant=self.restaurant, pk=pk).select_related("table").first()
        )
        if session is None:
            raise ServiceError("NOT_FOUND", "Not found.", 404)
        data = _summary(session)
        payload = session_payload(session)
        data["orders"] = payload["orders"]
        data["bill"] = payload["bill"]
        return Response(data)
