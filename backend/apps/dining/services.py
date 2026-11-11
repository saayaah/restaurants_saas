"""Dining session rules (D-041 to D-051). All writes run inside transactions with locks."""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import audit
from apps.core.errors import ServiceError
from apps.customers import services as checks
from apps.restaurants.models import Restaurant
from apps.restaurants.services import is_accepting_orders
from apps.tables.models import Table

from .auth import SESSION_TTL_SECONDS, hash_token, identity_for, new_token, raw_cookie
from .models import DiningSession

SESSION_TTL = timedelta(seconds=SESSION_TTL_SECONDS)


def _expire(session):
    """Close an idle session and remove its identity and token hash (D-045, D-028)."""
    session.status = DiningSession.Status.EXPIRED
    session.expired_at = timezone.now()
    session.identity_hmac = None
    session.session_token_hash = None
    session.save(update_fields=["status", "expired_at", "identity_hmac", "session_token_hash"])


def session_from_cookie(*, restaurant, raw):
    """Return the ACTIVE session for a cookie value, or raise. Enforces expiry on every request (D-029)."""
    if not raw:
        raise ServiceError("SESSION_REQUIRED", "Enter your table and phone number to start.", 401)
    session = DiningSession.objects.filter(
        restaurant=restaurant, session_token_hash=hash_token(raw)
    ).select_related("table").first()
    if session is None:
        raise ServiceError("SESSION_REQUIRED", "Enter your table and phone number to start.", 401)
    now = timezone.now()
    if session.status == DiningSession.Status.ACTIVE and session.expires_at <= now:
        _expire(session)
    if session.status == DiningSession.Status.EXPIRED:
        raise ServiceError("SESSION_EXPIRED", "Your session has ended. Start a new one to order.", 401)
    if session.status != DiningSession.Status.ACTIVE:
        raise ServiceError("SESSION_CLOSED", "This session is closed.", 409)
    return session


def expire_if_due(*, restaurant, raw):
    """Mark an idle session EXPIRED in its own committed write, before any order transaction starts.

    Returns True if this call expired a session. The caller then refuses the order with SESSION_EXPIRED.
    If the write ran inside the order transaction, the refusal would roll it back.
    """
    if not raw:
        return False
    session = DiningSession.objects.filter(
        restaurant=restaurant, session_token_hash=hash_token(raw), status=DiningSession.Status.ACTIVE
    ).first()
    if session is not None and session.expires_at <= timezone.now():
        _expire(session)
        return True
    return False


def touch(session):
    now = timezone.now()
    session.last_activity_at = now
    session.expires_at = now + SESSION_TTL
    session.save(update_fields=["last_activity_at", "expires_at"])


def ensure_session_allows_orders(*, restaurant, session):
    if not is_accepting_orders(restaurant):
        raise ServiceError("RESTAURANT_NOT_ACCEPTING_ORDERS", "This restaurant is not taking orders right now.", 403)


def _find_active(*, restaurant, table, identity):
    qs = DiningSession.objects.select_for_update().filter(
        restaurant=restaurant, identity_hmac=identity, status=DiningSession.Status.ACTIVE
    )
    qs = qs.filter(table=table) if table is not None else qs.filter(table__isnull=True)
    return qs.first()


def establish_or_restore(*, restaurant, table, identity):
    """Open a guest's session, or restore the ACTIVE one for the same guest and table (D-046).

    Returns (session, raw_token, restored). Must run inside a transaction. The table row (or the
    restaurant row, for self-service) is locked so simultaneous requests cannot create two sessions.
    """
    if table is not None:
        Table.objects.select_for_update().get(pk=table.pk)
    else:
        Restaurant.objects.select_for_update().get(pk=restaurant.pk)

    raw = new_token()
    now = timezone.now()
    existing = _find_active(restaurant=restaurant, table=table, identity=identity)
    if existing is not None:
        existing.session_token_hash = hash_token(raw)
        existing.last_activity_at = now
        existing.expires_at = now + SESSION_TTL
        existing.save(update_fields=["session_token_hash", "last_activity_at", "expires_at"])
        audit.record(action="SESSION_RESTORED", entity_type="dining_session", entity_id=existing.id,
                     restaurant_id=restaurant.id)
        return existing, raw, True

    session = DiningSession.objects.create(
        restaurant=restaurant,
        table=table,
        identity_hmac=identity,
        session_token_hash=hash_token(raw),
        last_activity_at=now,
        expires_at=now + SESSION_TTL,
    )
    audit.record(action="SESSION_OPENED", entity_type="dining_session", entity_id=session.id,
                 restaurant_id=restaurant.id)
    return session, raw, False


def open_session_from_check(*, restaurant, check_id, code, cookie_raw):
    """Verify the phone code, then open or restore the session (D-014 corrected, D-046).

    The phone number is used once to compute the identity HMAC, then discarded (D-013).
    """
    attempt, phone = checks.verify_code(restaurant=restaurant, attempt_id=check_id, code=code)
    table = attempt.table
    identity = identity_for(restaurant.id, phone)

    if cookie_raw:
        active = session_from_cookie_or_none(restaurant=restaurant, raw=cookie_raw)
        if active is not None and active.identity_hmac != identity:
            raise ServiceError(
                "SESSION_ELSEWHERE",
                "This browser already has an active session at this restaurant. Finish it first.",
                409,
            )

    try:
        with transaction.atomic():
            session, raw, restored = establish_or_restore(restaurant=restaurant, table=table, identity=identity)
    except IntegrityError:
        # A simultaneous request won the race. Restore the winner instead (D-050).
        with transaction.atomic():
            session, raw, restored = establish_or_restore(restaurant=restaurant, table=table, identity=identity)
    return session, raw, restored


def session_from_cookie_or_none(*, restaurant, raw):
    try:
        return session_from_cookie(restaurant=restaurant, raw=raw)
    except ServiceError:
        return None


def open_self_service_session(*, restaurant, check_id, code, cookie_raw):
    return open_session_from_check(restaurant=restaurant, check_id=check_id, code=code, cookie_raw=cookie_raw)


def expire_idle_sessions(limit=500):
    """Scheduled job: close sessions idle for 24 hours (D-051). Also returns how many were closed."""
    now = timezone.now()
    ids = list(
        DiningSession.objects.filter(status=DiningSession.Status.ACTIVE, expires_at__lte=now)
        .values_list("id", flat=True)[:limit]
    )
    if ids:
        DiningSession.objects.filter(id__in=ids).update(
            status=DiningSession.Status.EXPIRED,
            expired_at=now,
            identity_hmac=None,
            session_token_hash=None,
        )
        audit.record(action="SESSIONS_EXPIRED", entity_type="dining_session", entity_id="batch",
                     after={"count": len(ids)})
    return len(ids)


def raw_cookie_for(request, restaurant):
    return raw_cookie(request, restaurant)
