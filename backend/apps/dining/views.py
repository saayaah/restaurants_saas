"""Customer dining session endpoints (D-041 to D-048). Customers never see a session they do not hold."""
from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.customers import services as checks
from apps.customers.serializers import ConfirmCodeSerializer, StartCheckSerializer
from apps.menu.serializers import paise_to_rupees
from apps.ordering.models import Order
from apps.ordering.serializers import OrderCreateSerializer
from apps.ordering.services import place_order_in_session
from apps.tables.services import resolve_token

from . import services
from .auth import raw_cookie, set_session_cookie


def _restaurant_for(token):
    qr = resolve_token(token)
    if qr is None:
        raise ServiceError("NOT_FOUND", "This link is not valid.", 404)
    return qr.restaurant


def _check_origin(request, restaurant):
    """CSRF guard for cookie-bearing POSTs (D-043). Browsers send Origin on POST."""
    origin = request.META.get("HTTP_ORIGIN")
    if origin is None:
        if raw_cookie(request, restaurant):
            raise ServiceError("ORIGIN_REQUIRED", "This request must come from the restaurant's web page.", 403)
        return
    if origin not in settings.CORS_ALLOWED_ORIGINS:
        raise ServiceError("ORIGIN_NOT_ALLOWED", "This request is not allowed from this site.", 403)


def _order_payload(order):
    return {
        "order_id": str(order.id),
        "display_number": order.display_number,
        "status": order.status,
        "total": paise_to_rupees(order.total_paise),
        "created_at": order.created_at,
        "items": [
            {
                "name": item.name_snapshot,
                "quantity": item.quantity,
                "line_total": paise_to_rupees(item.line_total_paise),
                "options": [m.name_snapshot for m in item.modifiers.all()],
            }
            for item in order.items.all()
        ],
    }


def session_payload(session):
    from apps.billing import services as billing  # local import avoids a circular import
    from apps.billing.models import Bill, BillRequest

    orders = list(session.orders.order_by("created_at").prefetch_related("items__modifiers"))
    total = sum(o.total_paise for o in orders)
    bill = Bill.objects.filter(session=session).exclude(status="VOID").order_by("-issued_at").first()
    open_request = BillRequest.objects.filter(session=session, status__in=["PENDING", "PROCESSING"]).first()
    return {
        "bill_request_enabled": session.restaurant.bill_request_enabled,
        "bill_request_status": open_request.status if open_request else None,
        "bill": billing.bill_payload(bill) if bill else None,
        "mode": "dine_in" if session.table_id else "self_service",
        "table_number": session.table.number if session.table_id else None,
        "expires_at": session.expires_at,
        "running_total": paise_to_rupees(total),
        # Each order is shown separately. Orders from other sessions are never included.
        "orders": [_order_payload(o) for o in orders],
    }


class PublicAPIView(ServiceAwareAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []


class SessionCheckView(PublicAPIView):
    def post(self, request, token):
        restaurant = _restaurant_for(token)
        _check_origin(request, restaurant)
        data = StartCheckSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        attempt = checks.start_check(
            restaurant=restaurant, phone=values["phone"], mode=values["mode"],
            table_number=values["table_number"], table_token=values["table_token"],
        )
        return Response(
            {"check_id": str(attempt.id), "expires_in": 300, "resend_in": 60, "max_sends": checks.MAX_SENDS},
            status=201,
        )


class SessionCheckResendView(PublicAPIView):
    def post(self, request, token, check_id):
        restaurant = _restaurant_for(token)
        _check_origin(request, restaurant)
        attempt = checks.resend_code(restaurant=restaurant, attempt_id=check_id)
        return Response({"check_id": str(attempt.id), "sends": attempt.sends})


class SessionConfirmView(PublicAPIView):
    """Verifies the code, then opens or restores the session and sets its cookie (D-046)."""

    def post(self, request, token, check_id):
        restaurant = _restaurant_for(token)
        _check_origin(request, restaurant)
        data = ConfirmCodeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        session, raw, restored = services.open_session_from_check(
            restaurant=restaurant,
            check_id=check_id,
            code=data.validated_data["code"],
            cookie_raw=raw_cookie(request, restaurant),
        )
        body = session_payload(session)
        body["restored"] = restored
        response = Response(body, status=200)
        return set_session_cookie(response, restaurant, raw)


class SessionView(PublicAPIView):
    """Restores the session from the cookie, with no phone or code (D-046). Refreshes activity."""

    def get(self, request, token):
        restaurant = _restaurant_for(token)
        session = services.session_from_cookie(restaurant=restaurant, raw=raw_cookie(request, restaurant))
        services.touch(session)
        return Response(session_payload(session))


class SessionOrdersView(PublicAPIView):
    def post(self, request, token):
        restaurant = _restaurant_for(token)
        _check_origin(request, restaurant)
        data = OrderCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        order, created = place_order_in_session(
            restaurant_id=restaurant.id,
            raw_cookie=raw_cookie(request, restaurant),
            mode=values["mode"],
            lines=values["items"],
            idempotency_key=values["idempotency_key"],
        )
        body = _order_payload(order)
        body["created"] = created
        return Response(body, status=201 if created else 200)


class BillRequestView(PublicAPIView):
    """Request Bill button (D-015). Only offered when the restaurant has turned it on."""

    def post(self, request, token):
        from apps.billing import services as billing

        restaurant = _restaurant_for(token)
        _check_origin(request, restaurant)
        billing.request_bill(restaurant=restaurant, raw_cookie=raw_cookie(request, restaurant))
        session = services.session_from_cookie(restaurant=restaurant, raw=raw_cookie(request, restaurant))
        return Response(session_payload(session), status=201)
