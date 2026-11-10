from rest_framework.permissions import IsAuthenticated

from apps.core.views import ServiceAwareAPIView

from .permissions import IsRestaurantOwner


class OwnerAPIView(ServiceAwareAPIView):
    """Base for every owner-only endpoint. The restaurant is always the caller's own."""

    permission_classes = [IsAuthenticated, IsRestaurantOwner]

    @property
    def restaurant(self):
        return self.request.membership.restaurant


def get_for_restaurant(queryset, restaurant, pk):
    """Fetch an object only if it belongs to this restaurant. Otherwise 404 (tenant isolation)."""
    from apps.core.errors import ServiceError

    obj = queryset.filter(restaurant=restaurant, pk=pk).first()
    if obj is None:
        raise ServiceError("NOT_FOUND", "Not found.", 404)
    return obj
