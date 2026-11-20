from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.restaurants.base import OwnerAPIView, get_for_restaurant
from apps.restaurants.models import Restaurant
from apps.restaurants.permissions import IsPlatformAdmin

from . import services
from .models import LedgerEntry, SettlementPayment, Statement


class OwnerCommissionSummaryView(OwnerAPIView):
    def get(self, request):
        statements = Statement.objects.filter(restaurant=self.restaurant)
        return Response({
            "stats": services.restaurant_stats(self.restaurant),
            "statements": [services.statement_payload(s) for s in statements],
        })


class OwnerStatementPaymentView(OwnerAPIView):
    def post(self, request, pk):
        services.submit_reference(restaurant=self.restaurant, statement_id=pk,
                                  reference=request.data.get("reference", ""), actor=request.user)
        statement = get_for_restaurant(Statement.objects.all(), self.restaurant, pk)
        return Response(services.statement_payload(statement), status=201)


class AdminPlatformStatsView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        rows = []
        for restaurant in Restaurant.objects.all().order_by("name"):
            rows.append({"restaurant_id": str(restaurant.id), "name": restaurant.name,
                         "status": restaurant.status, **services.restaurant_stats(restaurant)})
        return Response({"restaurants": rows})


class AdminRestaurantCommissionView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request, pk):
        restaurant = Restaurant.objects.filter(pk=pk).first()
        if restaurant is None:
            raise ServiceError("NOT_FOUND", "Restaurant not found.", 404)
        ledger = LedgerEntry.objects.filter(restaurant=restaurant).order_by("-created_at")[:200]
        return Response({
            "stats": services.restaurant_stats(restaurant),
            "statements": [services.statement_payload(s) for s in restaurant.statements.all()],
            "ledger": [
                {"type": e.entry_type, "amount": f"{e.amount_paise / 100:.2f}", "reason": e.reason,
                 "created_at": e.created_at}
                for e in ledger
            ],
        })


class AdminGenerateStatementsView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request):
        created = services.generate_statements(actor=request.user)
        return Response({"created": created})


class AdminSettlementsView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        status = request.query_params.get("status", SettlementPayment.Status.SUBMITTED)
        payments = SettlementPayment.objects.filter(status=status).select_related("statement", "restaurant")
        return Response([
            {
                "id": str(p.id),
                "restaurant_name": p.restaurant.name,
                "reference": p.reference,
                "amount": f"{p.amount_paise / 100:.2f}",
                "period": f"{p.statement.period_start} to {p.statement.period_end}",
                "status": p.status,
                "submitted_at": p.submitted_at,
                "note": p.review_note,
            }
            for p in payments
        ])


class AdminSettlementVerifyView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request, pk):
        payment = services.verify_payment(payment_id=pk, actor=request.user, note=request.data.get("note", ""))
        return Response({"id": str(payment.id), "status": payment.status})


class AdminSettlementRejectView(ServiceAwareAPIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def post(self, request, pk):
        payment = services.reject_payment(payment_id=pk, actor=request.user, note=request.data.get("note", ""))
        return Response({"id": str(payment.id), "status": payment.status})
