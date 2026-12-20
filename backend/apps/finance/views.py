from datetime import date

from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import Role
from apps.common.audit import AuditedViewSetMixin, log_action
from apps.common.permissions import IsCenterStaff, StaffWriteOthersRead
from apps.common.scoping import scope_by_student

from . import services
from .models import Invoice, Payment
from .serializers import InvoiceSerializer, PaymentSerializer, TakePaymentSerializer


class InvoiceViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Staff manage invoices; parents and students see only their own."""

    serializer_class = InvoiceSerializer
    permission_classes = [StaffWriteOthersRead]
    filterset_fields = {"student": ["exact"], "group": ["exact"], "status": ["exact", "in"], "due_date": ["gte", "lte"]}
    search_fields = ["student__student_code", "student__user__first_name", "student__user__last_name", "description"]
    http_method_names = ["get", "post", "patch"]

    def get_queryset(self):
        qs = Invoice.objects.select_related("student__user", "group").prefetch_related("payments")
        if self.request.user.role == Role.TEACHER:
            return qs.none()  # teachers do not see family finances
        return scope_by_student(qs, self.request.user)

    @action(detail=False, methods=["get"])
    def overdue(self, request):
        qs = self.filter_queryset(self.get_queryset()).filter(
            status__in=[Invoice.Status.UNPAID, Invoice.Status.PARTIAL], due_date__lt=timezone.localdate()
        )
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @action(detail=True, methods=["post"], permission_classes=[IsCenterStaff])
    def pay(self, request, pk=None):
        invoice = self.get_object()
        s = TakePaymentSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            payment = services.take_payment(invoice, received_by=request.user, **s.validated_data)
        except ValueError as e:
            raise serializers.ValidationError({"amount": str(e)})
        log_action("payment", payment)
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[IsCenterStaff])
    def void(self, request, pk=None):
        invoice = self.get_object()
        if invoice.payments.exists():
            raise serializers.ValidationError("Refund the payments before voiding.")
        invoice.status = Invoice.Status.VOID
        invoice.save(update_fields=["status"])
        log_action("void", invoice)
        return Response(self.get_serializer(invoice).data)

    @action(detail=False, methods=["post"], permission_classes=[IsCenterStaff])
    def generate_monthly(self, request):
        try:
            month = date.fromisoformat(request.data.get("month") or str(timezone.localdate().replace(day=1)))
        except ValueError:
            raise serializers.ValidationError({"month": "Use YYYY-MM-DD."})
        created = services.generate_monthly_invoices(month)
        return Response({"created": created}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], permission_classes=[IsCenterStaff])
    def send_reminders(self, request):
        return Response({"sent": services.send_fee_reminders()})


class PaymentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Payments are created only through /invoices/{id}/pay/ and never edited."""

    serializer_class = PaymentSerializer
    filterset_fields = {"method": ["exact"], "paid_at": ["gte", "lte"], "invoice__student": ["exact"]}
    search_fields = ["receipt_number", "reference", "invoice__student__user__first_name"]

    def get_queryset(self):
        qs = Payment.objects.select_related("invoice__student__user", "received_by")
        if self.request.user.role == Role.TEACHER:
            return qs.none()
        return scope_by_student(qs, self.request.user, field="invoice__student")
