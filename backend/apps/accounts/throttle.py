"""Login throttling (Phase 8). Counts failed sign-ins per phone and per address, and locks for a while.

Phone numbers are stored only as a hash in the cache key, never in clear text.
"""
import hashlib

from django.conf import settings
from django.core.cache import cache

from apps.core.errors import ServiceError

LOCKED_MESSAGE = "Too many failed attempts. Please wait 15 minutes and try again."


def _key(kind, value):
    digest = hashlib.sha256(value.encode()).hexdigest()
    return f"login:{kind}:{digest}"


def _locked(kind, value):
    return cache.get(_key(f"{kind}-locked", value)) is not None


def check_locked(*, phone, ip):
    if _locked("phone", phone) or (ip and _locked("ip", ip)):
        raise ServiceError("LOGIN_LOCKED", LOCKED_MESSAGE, 429)


def _bump(kind, value, limit):
    counter_key = _key(f"{kind}-count", value)
    cache.add(counter_key, 0, timeout=settings.LOGIN_LOCK_SECONDS)
    try:
        count = cache.incr(counter_key)
    except ValueError:
        cache.set(counter_key, 1, timeout=settings.LOGIN_LOCK_SECONDS)
        count = 1
    if count >= limit:
        cache.set(_key(f"{kind}-locked", value), True, timeout=settings.LOGIN_LOCK_SECONDS)


def record_failure(*, phone, ip):
    _bump("phone", phone, settings.LOGIN_MAX_FAILURES_PER_PHONE)
    if ip:
        _bump("ip", ip, settings.LOGIN_MAX_FAILURES_PER_IP)


def clear(*, phone):
    cache.delete(_key("phone-count", phone))
    cache.delete(_key("phone-locked", phone))
