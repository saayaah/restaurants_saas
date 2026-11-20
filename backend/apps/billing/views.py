"""Owner billing endpoints (Phase 6). Only the owner handles bills and payments; kitchen staff never do."""
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.dining.models import DiningSession
from apps.restaurants.base import OwnerAPIView

from . import services
from .models import Bill, BillRequest


class BillRequestListView(OwnerAPIView):
    def get(self, request):
        open_requests = BillRequest.objects.filter(
            restaurant=self.restaurant, status__in=["PENDING", "PROCESSING"]
        ).select_related("session__table")
        return Response([
            {
                "id": str(r.id),
                "session_id": str(r.session_id),
                "table_number": r.session.table.number if r.session.table_id else None,
                "status": r.status,
                "requested_at": r.requested_at,
            }
            for r in open_requests
        ])


class BillRequestStatusView(OwnerAPIView):
    def post(self, request, pk):
        to_status = request.data.get("to_status", "")
        req = services.update_bill_request(restaurant=self.restaurant, request_id=pk,
                                           to_status=to_status, actor=request.user)
        return Response({"id": str(req.id), "status": req.status})


class SessionBillView(OwnerAPIView):
    def post(self, request, pk):
        bill = services.issue_bill(restaurant=self.restaurant, session_id=pk, actor=request.user)
        return Response(services.bill_payload(bill), status=201)


class BillPaymentView(OwnerAPIView):
    def post(self, request, pk):
        method = request.data.get("method", "")
        if method not in dict(services.Payment.Method.choices):
            raise ServiceError("INVALID_METHOD", "Choose cash, card or UPI.", 422)
        amount = services.rupees_to_paise(request.data.get("amount", ""))
        bill = services.record_payment(restaurant=self.restaurant, bill_id=pk, amount_paise=amount,
                                       method=method, actor=request.user)
        return Response(services.bill_payload(bill), status=201)


class BillVoidView(OwnerAPIView):
    def post(self, request, pk):
        bill = services.void_bill(restaurant=self.restaurant, bill_id=pk, actor=request.user,
                                  reason=request.data.get("reason", ""))
        return Response(services.bill_payload(bill))


class SessionCloseView(OwnerAPIView):
    def post(self, request, pk):
        session = services.close_session(restaurant=self.restaurant, session_id=pk, actor=request.user)
        return Response({"id": str(session.id), "status": session.status})
