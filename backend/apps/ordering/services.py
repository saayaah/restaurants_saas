"""Order placement inside an active dining session (D-043, D-048, D-050).

The session comes from the cookie. The table comes from the session. The browser never supplies a table.
"""
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import audit
from apps.core.errors import ServiceError
from apps.dining import services as dining
from apps.dining.models import DiningSession
from apps.restaurants.models import Restaurant
from apps.restaurants.services import is_accepting_orders

from .models import Order, OrderItem, OrderItemModifier, OrderStatusHistory
from .pricing import price_cart


def _mode_for_session(session):
    return Order.Mode.DINE_IN if session.table_id else Order.Mode.SELF_SERVICE


def place_order_in_session(*, restaurant_id, raw_cookie, mode, lines, idempotency_key):
    """Create one order, or return the original if this idempotency key was already used.

    Returns (order, created). Everything runs in one transaction: any failure saves nothing.
    """
    key = (idempotency_key or "").strip()
    if not key or len(key) > 64:
        raise ServiceError("IDEMPOTENCY_KEY_REQUIRED", "Each order needs a unique key.", 422)

    restaurant_for_expiry = Restaurant.objects.get(pk=restaurant_id)
    if dining.expire_if_due(restaurant=restaurant_for_expiry, raw=raw_cookie):
        raise ServiceError("SESSION_EXPIRED", "Your session has ended. Start a new one to order.", 401)

    try:
        with transaction.atomic():
            restaurant = Restaurant.objects.select_for_update().get(pk=restaurant_id)
            session = dining.session_from_cookie(restaurant=restaurant, raw=raw_cookie)
            session = DiningSession.objects.select_for_update().get(pk=session.pk)
            dining.ensure_session_allows_orders(restaurant=restaurant, session=session)

            existing = Order.objects.filter(dining_session=session, idempotency_key=key).first()
            if existing is not None:
                return existing, False

            from apps.billing.services import session_is_billed  # local import avoids a circular import
            if session_is_billed(session):
                raise ServiceError("SESSION_BILLED", "Your bill is ready, so new orders are closed. Please ask the staff.", 409)

            if not is_accepting_orders(restaurant):
                raise ServiceError("RESTAURANT_NOT_ACCEPTING_ORDERS", "This restaurant is not taking orders right now.", 403)
            if mode != "dine_in":
                raise ServiceError("MODE_NOT_AVAILABLE", "Only dine-in ordering is available for now.", 422)
            if mode != _mode_for_session(session):
                raise ServiceError("MODE_MISMATCH", "This order does not match your session's ordering option.", 422)
            if mode not in restaurant.enabled_modes:
                raise ServiceError("MODE_NOT_AVAILABLE", "This ordering option is not offered by the restaurant.", 422)

            priced, subtotal = price_cart(restaurant=restaurant, lines=lines)

            restaurant.display_sequence_counter += 1
            display_number = restaurant.display_sequence_counter
            restaurant.save(update_fields=["display_sequence_counter", "updated_at"])

            order = Order.objects.create(
                restaurant=restaurant,
                dining_session=session,
                table=session.table,
                mode=mode,
                status=Order.Status.RECEIVED,
                display_number=display_number,
                subtotal_paise=subtotal,
                total_paise=subtotal,
                idempotency_key=key,
            )
            for line in priced:
                order_item = OrderItem.objects.create(
                    order=order,
                    menu_item=line.item,
                    name_snapshot=line.item.name,
                    unit_price_paise=line.unit_paise,
                    quantity=line.quantity,
                    line_total_paise=line.line_paise,
                    notes=line.notes[:200],
                )
                for priced_option in line.options:
                    OrderItemModifier.objects.create(
                        order_item=order_item,
                        option=priced_option.option,
                        name_snapshot=priced_option.option.name,
                        price_paise=priced_option.price_paise,
                    )
            OrderStatusHistory.objects.create(order=order, to_status=Order.Status.RECEIVED, actor_role="CUSTOMER")
            dining.touch(session)
            audit.record(
                action="ORDER_PLACED",
                entity_type="order",
                entity_id=order.id,
                restaurant_id=restaurant.id,
                after={"display_number": display_number, "total_paise": subtotal, "mode": mode},
            )
            return order, True
    except IntegrityError:
        # A simultaneous submission with the same key won. Return that order (D-050).
        existing = Order.objects.filter(dining_session__restaurant_id=restaurant_id, idempotency_key=key).first()
        if existing is None:
            raise
        return existing, False
