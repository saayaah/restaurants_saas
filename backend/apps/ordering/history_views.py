import datetime

from django.utils import timezone
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.restaurants.base import OwnerAPIView

from .models import Order


class OrderHistoryView(OwnerAPIView):
    """One day's orders for the owner, with totals. Defaults to today (the restaurant's local time)."""

    def get(self, request):
        raw = request.query_params.get("date")
        try:
            day = datetime.date.fromisoformat(raw) if raw else timezone.localdate()
        except ValueError:
            raise ServiceError("INVALID_DATE", "Use the date format YYYY-MM-DD.", 422)
        tz = timezone.get_current_timezone()
        start = timezone.make_aware(datetime.datetime.combine(day, datetime.time.min), tz)
        end = start + datetime.timedelta(days=1)
        orders = (
            Order.objects.filter(restaurant=self.restaurant, created_at__gte=start, created_at__lt=end)
            .select_related("table")
            .prefetch_related("items")
            .order_by("created_at")
        )
        completed = [o for o in orders if o.status == "COMPLETED"]
        rejected = [o for o in orders if o.status == "REJECTED"]
        return Response({
            "date": day.isoformat(),
            "summary": {
                "orders": orders.count(),
                "completed": len(completed),
                "rejected": len(rejected),
                "in_progress": orders.count() - len(completed) - len(rejected),
                "revenue": f"{sum(o.total_paise for o in completed) / 100:.2f}",
            },
            "orders": [
                {
                    "display_number": o.display_number,
                    "table_number": o.table.number if o.table_id else None,
                    "status": o.status,
                    "total": f"{o.total_paise / 100:.2f}",
                    "time": o.created_at,
                    "items": [{"name": i.name_snapshot, "quantity": i.quantity} for i in o.items.all()],
                }
                for o in orders
            ],
        })
