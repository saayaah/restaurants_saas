"""Bills, counter payments, bill requests and closing sessions (D-015, D-045, Phase 6).

Money is always in paise. Payments are recorded only by the owner at the counter.
"""
from decimal import ROUND_HALF_UP, Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from apps.core import audit
from apps.core.errors import ServiceError
from apps.dining import services as dining
from apps.dining.models import DiningSession
from apps.realtime.broadcast import kitchen_group, publish
from apps.restaurants.models import Restaurant

from .models import Bill, BillRequest, Payment

IN_PROGRESS = ["RECEIVED", "PREPARING", "READY"]
# Orders that are still being cooked. A Ready order counts as ready to serve, so the bill can be issued.
UNSERVED = ["RECEIVED", "PREPARING"]
BILL_TRANSITIONS = {"PENDING": "PROCESSING", "PROCESSING": "COMPLETED"}


def open_bill(session):
    return Bill.objects.filter(session=session, status=Bill.Status.ISSUED).first()


def session_is_billed(session):
    """True while a bill is open. Orders are locked then (Phase 6 rule)."""
    return Bill.objects.filter(session=session, status=Bill.Status.ISSUED).exists()


def _paid(bill):
    return bill.payments.aggregate(total=Sum("amount_paise"))["total"] or 0


def issue_bill(*, restaurant, session_id, actor):
    with transaction.atomic():
        session = DiningSession.objects.select_for_update().filter(pk=session_id, restaurant=restaurant).first()
        if session is None:
            raise ServiceError("NOT_FOUND", "Session not found.", 404)
        if session.status != DiningSession.Status.ACTIVE:
            raise ServiceError("SESSION_CLOSED", "This session is no longer active.", 409)
        if open_bill(session):
            raise ServiceError("BILL_ALREADY_ISSUED", "A bill is already open for this session.", 409)

        orders = session.orders.all()
        if orders.filter(status__in=UNSERVED).exists():
            raise ServiceError("ORDERS_IN_PROGRESS", "Some orders are still being prepared. Finish them first.", 409)
        total = sum(o.total_paise for o in orders.exclude(status="REJECTED"))
        if total == 0:
            raise ServiceError("NOTHING_TO_BILL", "There are no orders to bill yet.", 422)

        bill = Bill.objects.create(restaurant=restaurant, session=session, total_paise=total, issued_by=actor)
        audit.record(action="BILL_ISSUED", entity_type="bill", entity_id=bill.id, actor=actor,
                     restaurant_id=restaurant.id, after={"total_paise": total})
    return bill


def record_payment(*, restaurant, bill_id, amount_paise, method, actor):
    with transaction.atomic():
        bill = Bill.objects.select_for_update().filter(pk=bill_id, restaurant=restaurant).first()
        if bill is None:
            raise ServiceError("NOT_FOUND", "Bill not found.", 404)
        if bill.status != Bill.Status.ISSUED:
            raise ServiceError("BILL_NOT_OPEN", "This bill is not open for payment.", 409)
        balance = bill.total_paise - _paid(bill)
        if amount_paise <= 0 or amount_paise > balance:
            raise ServiceError("INVALID_AMOUNT", f"Enter an amount between ₹0.01 and ₹{balance / 100:.2f}.", 422)

        Payment.objects.create(bill=bill, amount_paise=amount_paise, method=method, recorded_by=actor)
        if _paid(bill) == bill.total_paise:
            bill.status = Bill.Status.PAID
            bill.paid_at = timezone.now()
            bill.save(update_fields=["status", "paid_at"])
        audit.record(action="PAYMENT_RECORDED", entity_type="bill", entity_id=bill.id, actor=actor,
                     restaurant_id=restaurant.id, after={"amount_paise": amount_paise, "method": method})
    return bill


def void_bill(*, restaurant, bill_id, actor, reason):
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("REASON_REQUIRED", "Enter a reason for voiding this bill.", 422)
    with transaction.atomic():
        bill = Bill.objects.select_for_update().filter(pk=bill_id, restaurant=restaurant).first()
        if bill is None:
            raise ServiceError("NOT_FOUND", "Bill not found.", 404)
        if bill.status != Bill.Status.ISSUED:
            raise ServiceError("BILL_NOT_OPEN", "Only an open bill can be voided.", 409)
        if bill.payments.exists():
            raise ServiceError("BILL_HAS_PAYMENTS", "A bill with payments cannot be voided.", 409)
        bill.status = Bill.Status.VOID
        bill.voided_at = timezone.now()
        bill.void_reason = reason
        bill.save(update_fields=["status", "voided_at", "void_reason"])
        audit.record(action="BILL_VOIDED", entity_type="bill", entity_id=bill.id, actor=actor,
                     restaurant_id=restaurant.id, reason=reason)
    return bill


def request_bill(*, restaurant, raw_cookie):
    """Guest presses Request bill. If every order is completed, the bill is issued at once and shown on the guest's phone.
    If food is still being prepared, the request waits for the staff."""
    if not restaurant.bill_request_enabled:
        raise ServiceError("BILL_REQUEST_DISABLED", "Bill requests are not offered here. Please ask the staff.", 403)
    session = dining.session_from_cookie(restaurant=restaurant, raw=raw_cookie)
    if open_bill(session):
        raise ServiceError("BILL_ALREADY_ISSUED", "Your bill is already ready.", 409)
    if not session.orders.exclude(status="REJECTED").exists():
        raise ServiceError("NOTHING_TO_BILL", "Order something first, then ask for the bill.", 422)
    try:
        with transaction.atomic():
            req = BillRequest.objects.create(restaurant=restaurant, session=session)
    except IntegrityError:
        raise ServiceError("REQUEST_ALREADY_OPEN", "The staff already know you asked for the bill.", 409)
    if not session.orders.filter(status__in=UNSERVED).exists():
        issue_bill(restaurant=restaurant, session_id=session.id, actor=None)
        req.status = BillRequest.Status.PROCESSING
        req.processing_at = timezone.now()
        req.save(update_fields=["status", "processing_at"])
    publish(kitchen_group(restaurant.id), {"type": "bill_request.created",
                                           "request": {"id": str(req.id), "session_id": str(session.id),
                                                       "table_number": session.table.number if session.table_id else None,
                                                       "status": req.status}})
    return req


def update_bill_request(*, restaurant, request_id, to_status, actor):
    with transaction.atomic():
        request = BillRequest.objects.select_for_update().filter(pk=request_id, restaurant=restaurant).first()
        if request is None:
            raise ServiceError("NOT_FOUND", "Bill request not found.", 404)
        if BILL_TRANSITIONS.get(request.status) != to_status:
            raise ServiceError("INVALID_TRANSITION", f"A bill request cannot move from {request.status} to {to_status}.", 409)
        now = timezone.now()
        request.status = to_status
        request.handled_by = actor
        if to_status == "PROCESSING":
            request.processing_at = now
        else:
            request.completed_at = now
        request.save()
    publish(kitchen_group(restaurant.id), {"type": "bill_request.status_changed",
                                           "request": {"id": str(request.id), "status": request.status}})
    return request


def close_session(*, restaurant, session_id, actor):
    with transaction.atomic():
        session = DiningSession.objects.select_for_update().filter(pk=session_id, restaurant=restaurant).first()
        if session is None:
            raise ServiceError("NOT_FOUND", "Session not found.", 404)
        if session.status != DiningSession.Status.ACTIVE:
            raise ServiceError("SESSION_CLOSED", "This session is already closed.", 409)
        if session.orders.filter(status__in=IN_PROGRESS).exists():
            raise ServiceError("ORDERS_IN_PROGRESS", "Some orders are still in progress.", 409)
        billable = session.orders.exclude(status="REJECTED").exists()
        if billable and not Bill.objects.filter(session=session, status=Bill.Status.PAID).exists():
            raise ServiceError("BILL_NOT_PAID", "The bill must be paid before the session can be closed.", 409)
        if open_bill(session):
            raise ServiceError("BILL_NOT_PAID", "The open bill must be paid or voided first.", 409)

        now = timezone.now()
        session.status = DiningSession.Status.COMPLETED
        session.completed_at = now
        session.identity_hmac = None          # D-045: identity and token hash are cleared at completion
        session.session_token_hash = None
        session.save(update_fields=["status", "completed_at", "identity_hmac", "session_token_hash"])
        BillRequest.objects.filter(session=session).exclude(status="COMPLETED").update(
            status="COMPLETED", completed_at=now)
        audit.record(action="SESSION_COMPLETED", entity_type="dining_session", entity_id=session.id,
                     actor=actor, restaurant_id=restaurant.id)
    return session


def bill_payload(bill):
    paid = _paid(bill)
    return {
        "id": str(bill.id),
        "status": bill.status,
        "total": f"{bill.total_paise / 100:.2f}",
        "paid": f"{paid / 100:.2f}",
        "balance": f"{(bill.total_paise - paid) / 100:.2f}",
        "issued_at": bill.issued_at,
        "payments": [
            {"amount": f"{p.amount_paise / 100:.2f}", "method": p.method, "recorded_at": p.recorded_at}
            for p in bill.payments.all()
        ],
    }


def rupees_to_paise(text):
    try:
        value = Decimal(str(text).strip())
    except Exception:
        raise ServiceError("INVALID_AMOUNT", "Enter an amount in rupees, for example 250.00.", 422)
    return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
