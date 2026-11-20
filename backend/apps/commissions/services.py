"""Commission rules: ledger entries, weekly statements, reference checks and verification."""
import re
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.core import audit
from apps.core.errors import ServiceError
from apps.ordering.models import Order
from apps.restaurants.models import Restaurant

from .models import LedgerEntry, SettlementPayment, Statement

REFERENCE_PATTERN = re.compile(r"^[A-Z0-9]{6,30}$")


# ---------- ledger ----------

def record_completed_order(*, order, actor=None):
    """₹1 per table session, not per order (D-016 amended). Charged once, when the session's first order is completed.
    The session row is locked so two orders finishing at the same moment cannot both charge it."""
    from apps.dining.models import DiningSession

    with transaction.atomic():
        DiningSession.objects.select_for_update().filter(pk=order.dining_session_id).first()
        already = LedgerEntry.objects.filter(
            entry_type=LedgerEntry.EntryType.COMMISSION,
            order__dining_session_id=order.dining_session_id,
        ).exists()
        if already:
            return
        LedgerEntry.objects.create(
            restaurant=order.restaurant, order=order, entry_type=LedgerEntry.EntryType.COMMISSION,
            amount_paise=settings.COMMISSION_PAISE_PER_ORDER, created_by=actor,
            reason=f"Table session (first completed order #{order.display_number})",
        )


def add_adjustment(*, restaurant, amount_paise, reason, actor):
    reason = (reason or "").strip()
    if not reason:
        raise ServiceError("REASON_REQUIRED", "Enter a reason for this adjustment.", 422)
    with transaction.atomic():
        entry = LedgerEntry.objects.create(restaurant=restaurant, entry_type=LedgerEntry.EntryType.ADJUSTMENT,
                                           amount_paise=amount_paise, reason=reason, created_by=actor)
        audit.record(action="COMMISSION_ADJUSTED", entity_type="ledger", entity_id=entry.id, actor=actor,
                     restaurant_id=restaurant.id, after={"amount_paise": amount_paise}, reason=reason)
    return entry


# ---------- statements ----------

def last_completed_week(today):
    """Monday to Sunday of the week before `today`'s week."""
    this_monday = today - timedelta(days=today.weekday())
    period_end = this_monday - timedelta(days=1)
    return period_end - timedelta(days=6), period_end


def _local_bounds(start, end):
    tz = timezone.get_current_timezone()
    return (timezone.make_aware(datetime.combine(start, time.min), tz),
            timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min), tz))


def generate_statements(*, today=None, actor=None):
    """Create statements for the last completed week. Safe to run again: each restaurant gets one per week."""
    today = today or timezone.localdate()
    start, end = last_completed_week(today)
    lower, upper = _local_bounds(start, end)
    now = timezone.now()
    created = 0
    for restaurant in Restaurant.objects.all():
        entries = LedgerEntry.objects.filter(restaurant=restaurant, created_at__gte=lower, created_at__lt=upper)
        counts = entries.aggregate(orders=Count("id", filter=Q(entry_type=LedgerEntry.EntryType.COMMISSION)),
                                   total=Sum("amount_paise"))
        if not counts["orders"] and not counts["total"]:
            continue
        if Statement.objects.filter(restaurant=restaurant, period_start=start).exists():
            continue
        try:
            with transaction.atomic():
                statement = Statement.objects.create(
                    restaurant=restaurant, period_start=start, period_end=end,
                    order_count=counts["orders"] or 0, amount_paise=counts["total"] or 0,
                    issued_at=now,
                    due_at=now + timedelta(days=settings.PAYMENT_GRACE_DAYS),
                )
                audit.record(action="STATEMENT_ISSUED", entity_type="statement", entity_id=statement.id,
                             actor=actor, restaurant_id=restaurant.id,
                             after={"period": f"{start}..{end}", "amount_paise": statement.amount_paise})
                created += 1
        except IntegrityError:
            continue
    return created


# ---------- settlement ----------

def submit_reference(*, restaurant, statement_id, reference, actor):
    ref = (reference or "").strip().upper()
    if not REFERENCE_PATTERN.match(ref):
        raise ServiceError("INVALID_REFERENCE", "Enter the UPI transaction reference (6 to 30 letters or digits).", 422)
    with transaction.atomic():
        statement = Statement.objects.select_for_update().filter(pk=statement_id, restaurant=restaurant).first()
        if statement is None:
            raise ServiceError("NOT_FOUND", "Statement not found.", 404)
        if statement.status == Statement.Status.PAID:
            raise ServiceError("ALREADY_PAID", "This statement is already paid.", 409)
        if statement.payments.filter(status=SettlementPayment.Status.SUBMITTED).exists():
            raise ServiceError("PAYMENT_PENDING", "A payment for this statement is already waiting to be checked.", 409)
        if SettlementPayment.objects.filter(reference=ref).exists():
            raise ServiceError("REFERENCE_ALREADY_USED", "This reference has already been submitted.", 409)
        try:
            payment = SettlementPayment.objects.create(
                statement=statement, restaurant=restaurant, reference=ref,
                amount_paise=statement.amount_paise, submitted_by=actor,
            )
        except IntegrityError:
            raise ServiceError("REFERENCE_ALREADY_USED", "This reference has already been submitted.", 409)
        audit.record(action="PAYMENT_REFERENCE_SUBMITTED", entity_type="settlement", entity_id=payment.id,
                     actor=actor, restaurant_id=restaurant.id, after={"statement": str(statement.id)})
    return payment


def _review(payment_id, actor, status, note):
    with transaction.atomic():
        payment = SettlementPayment.objects.select_for_update().select_related("statement").filter(pk=payment_id).first()
        if payment is None:
            raise ServiceError("NOT_FOUND", "Payment not found.", 404)
        if payment.status != SettlementPayment.Status.SUBMITTED:
            raise ServiceError("ALREADY_REVIEWED", "This payment has already been checked.", 409)
        now = timezone.now()
        payment.status = status
        payment.reviewed_by = actor
        payment.reviewed_at = now
        payment.review_note = (note or "").strip()
        payment.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note"])
        if status == SettlementPayment.Status.VERIFIED:
            statement = payment.statement
            statement.status = Statement.Status.PAID
            statement.paid_at = now
            statement.save(update_fields=["status", "paid_at"])
        audit.record(action=f"PAYMENT_{status}", entity_type="settlement", entity_id=payment.id, actor=actor,
                     restaurant_id=payment.restaurant_id, reason=payment.review_note)
    return payment


def verify_payment(*, payment_id, actor, note=""):
    if not actor.is_platform_admin:
        raise ServiceError("FORBIDDEN", "Only the platform administrator can check payments.", 403)
    return _review(payment_id, actor, SettlementPayment.Status.VERIFIED, note)


def reject_payment(*, payment_id, actor, note=""):
    if not actor.is_platform_admin:
        raise ServiceError("FORBIDDEN", "Only the platform administrator can check payments.", 403)
    if not (note or "").strip():
        raise ServiceError("REASON_REQUIRED", "Say why the payment is rejected, so the restaurant can correct it.", 422)
    return _review(payment_id, actor, SettlementPayment.Status.REJECTED, note)


# ---------- views of the numbers ----------

def statement_payload(statement):
    now = timezone.now()
    overdue = statement.status == Statement.Status.OPEN and now > statement.due_at
    upi = {"pa": settings.PLATFORM_UPI_ID, "pn": settings.PLATFORM_UPI_NAME,
           "am": f"{statement.amount_paise / 100:.2f}", "cu": "INR",
           "tn": f"Commission {statement.period_start:%d %b}-{statement.period_end:%d %b %Y}"}
    return {
        "id": str(statement.id),
        "period_start": statement.period_start,
        "period_end": statement.period_end,
        "order_count": statement.order_count,
        "amount": f"{statement.amount_paise / 100:.2f}",
        "due_at": statement.due_at,
        "status": statement.status,
        "overdue": overdue,
        "upi_qr_data": f"upi://pay?pa={upi['pa']}&pn={upi['pn']}&am={upi['am']}&cu=INR&tn={upi['tn']}" if upi["pa"] else None,
        "payments": [
            {"reference": p.reference, "status": p.status, "submitted_at": p.submitted_at, "note": p.review_note}
            for p in statement.payments.all()
        ],
    }


def restaurant_stats(restaurant):
    orders = Order.objects.filter(restaurant=restaurant)
    entries = LedgerEntry.objects.filter(restaurant=restaurant)
    generated = entries.aggregate(t=Sum("amount_paise"))["t"] or 0
    paid = Statement.objects.filter(restaurant=restaurant, status=Statement.Status.PAID).aggregate(t=Sum("amount_paise"))["t"] or 0
    outstanding = Statement.objects.filter(restaurant=restaurant, status=Statement.Status.OPEN).aggregate(t=Sum("amount_paise"))["t"] or 0
    return {
        "total_orders": orders.count(),
        "completed_orders": orders.filter(status=Order.Status.COMPLETED).count(),
        "rejected_orders": orders.filter(status=Order.Status.REJECTED).count(),
        "in_progress_orders": orders.filter(status__in=["RECEIVED", "PREPARING", "READY"]).count(),
        "eligible_commission_orders": entries.filter(entry_type=LedgerEntry.EntryType.COMMISSION).count(),
        "commission_generated": f"{generated / 100:.2f}",
        "commission_paid": f"{paid / 100:.2f}",
        "outstanding": f"{outstanding / 100:.2f}",
    }
