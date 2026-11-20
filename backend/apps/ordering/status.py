"""Order status rules (D-022, D-024, D-025). One table decides who may move an order where."""
from django.db import transaction
from django.utils import timezone

from apps.core import audit
from apps.core.errors import ServiceError
from apps.dining.models import DiningSession
from apps.realtime.broadcast import kitchen_group, publish, session_group

from .models import Order, OrderStatusHistory

R, P, Y, C, J = Order.Status.RECEIVED, Order.Status.PREPARING, Order.Status.READY, Order.Status.COMPLETED, Order.Status.REJECTED

# (from, to) -> roles allowed to make the change
ALLOWED = {
    (R, P): {"OWNER", "KITCHEN"},
    (P, Y): {"OWNER", "KITCHEN"},
    (Y, C): {"OWNER"},          # D-025: only the owner completes an order
    (R, J): {"OWNER"},          # D-022: rejection with a reason, before preparation
}


def payload_for(order):
    """What the kitchen and session screens may see. No phone numbers, no session identity."""
    return {
        "order_id": str(order.id),
        "display_number": order.display_number,
        "table_number": order.table.number if order.table_id else None,
        "status": order.status,
        "created_at": order.created_at.isoformat(),
        "items": [
            {
                "name": item.name_snapshot,
                "quantity": item.quantity,
                "notes": item.notes,
                "options": [m.name_snapshot for m in item.modifiers.all()],
            }
            for item in order.items.all()
        ],
    }


def change_status(*, restaurant, order_id, to_status, actor, role, reason=""):
    reason = (reason or "").strip()
    with transaction.atomic():
        # Lock only the order row. Joining the nullable table link here breaks PostgreSQL's FOR UPDATE.
        order = Order.objects.select_for_update().filter(pk=order_id, restaurant=restaurant).first()
        if order is None:
            raise ServiceError("NOT_FOUND", "Order not found.", 404)

        key = (order.status, to_status)
        if key not in ALLOWED:
            raise ServiceError("INVALID_TRANSITION", f"An order cannot move from {order.status} to {to_status}.", 409)
        if role not in ALLOWED[key]:
            raise ServiceError("ROLE_NOT_ALLOWED", "Your role cannot make this change.", 403)
        if to_status == J and not reason:
            raise ServiceError("REASON_REQUIRED", "Enter a reason for rejecting this order.", 422)

        from_status = order.status
        order.status = to_status
        order.save(update_fields=["status", "updated_at"])
        OrderStatusHistory.objects.create(
            order=order, from_status=from_status, to_status=to_status, actor=actor,
            actor_role=role, reason=reason,
        )
        if to_status == C:
            # D-016: a completed order earns exactly one commission entry, in the same transaction.
            from apps.commissions.services import record_completed_order  # local import avoids a cycle
            record_completed_order(order=order, actor=actor)
        audit.record(
            action="ORDER_STATUS_CHANGED", entity_type="order", entity_id=order.id, actor=actor,
            restaurant_id=restaurant.id, before={"status": from_status}, after={"status": to_status},
            reason=reason,
        )
        event = payload_for(order)
        session_id = order.dining_session_id

    # Publish only after the database change is committed (no event for a change that rolled back).
    def _send():
        publish(kitchen_group(restaurant.id), {"type": "order.status_changed", "order": event})
        publish(session_group(session_id), {"type": "order.status_changed", "order": {
            "order_id": event["order_id"], "display_number": event["display_number"], "status": event["status"],
        }})

    transaction.on_commit(_send)
    return order
