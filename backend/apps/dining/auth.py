"""Session cookie, token hashing and the identity HMAC (D-028, D-043, D-049)."""
import hashlib
import hmac
import secrets

from django.conf import settings

SESSION_TTL_SECONDS = 24 * 60 * 60
COOKIE_PREFIX = "rs_s_"


def new_token():
    return secrets.token_urlsafe(32)


def hash_token(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def identity_for(restaurant_id, phone):
    """Restaurant-scoped keyed HMAC of a verified phone number. The phone itself is not kept."""
    key = settings.DINING_IDENTITY_KEY.encode()
    message = f"{restaurant_id}|{phone}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def cookie_name(restaurant):
    return f"{COOKIE_PREFIX}{restaurant.id.hex[:16]}"


def set_session_cookie(response, restaurant, raw_token):
    response.set_cookie(
        cookie_name(restaurant),
        raw_token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
        path="/",
    )
    return response


def raw_cookie(request, restaurant):
    return request.COOKIES.get(cookie_name(restaurant), "")
