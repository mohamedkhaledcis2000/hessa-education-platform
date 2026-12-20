from decimal import Decimal

from rest_framework import serializers

from .models import Invoice, Payment


class PaymentSerializer(serializers.ModelSerializer):
    received_by_name = serializers.CharField(source="received_by.__str__", default=None, read_only=True)
    student_name = serializers.CharField(source="invoice.student.user.get_full_name", read_only=True)
    invoice_description = serializers.CharField(source="invoice.description", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id", "invoice", "invoice_description", "student_name", "amount", "method", "reference",
            "receipt_number", "received_by", "received_by_name", "is_refund", "paid_at",
        ]
        read_only_fields = ["receipt_number", "received_by", "is_refund", "paid_at"]


class InvoiceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    student_code = serializers.CharField(source="student.student_code", read_only=True)
    group_name = serializers.CharField(source="group.name", default=None, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    paid = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id", "student", "student_name", "student_code", "group", "group_name", "description", "period",
            "amount", "discount", "discount_reason", "total", "paid", "balance", "due_date", "status",
            "payments", "created_at",
        ]
        read_only_fields = ["status", "created_at"]

    def validate(self, attrs):
        amount = attrs.get("amount", getattr(self.instance, "amount", 0))
        discount = attrs.get("discount", getattr(self.instance, "discount", 0))
        if discount > amount:
            raise serializers.ValidationError({"discount": "Discount cannot exceed the amount."})
        return attrs


class TakePaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    method = serializers.ChoiceField(choices=Payment.Method.choices)
    reference = serializers.CharField(required=False, allow_blank=True, max_length=100)
