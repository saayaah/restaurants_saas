from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.restaurants.models import RestaurantMembership


def staff_from_token(raw):
    """Return (user, membership) for a valid staff access token, or (None, None)."""
    try:
        token = AccessToken(raw)
        user = User.objects.get(pk=token["sub"], is_active=True)
    except (TokenError, User.DoesNotExist, KeyError):
        return None, None
    membership = (
        RestaurantMembership.objects.select_related("restaurant")
        .filter(user=user, is_active=True, role__in=["OWNER", "KITCHEN"]).first()
    )
    return (user, membership) if membership else (None, None)
