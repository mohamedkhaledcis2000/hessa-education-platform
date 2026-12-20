from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import StudentProfile


class Invoice(models.Model):
    class Status(models.TextChoices):
        UNPAID = "unpaid", _("Unpaid")
        PARTIAL = "partial", _("Partly paid")
        PAID = "paid", _("Paid")
        VOID = "void", _("Void")

    student = models.ForeignKey(StudentProfile, on_delete=models.PROTECT, related_name="invoices")
    group = models.ForeignKey("academics.Group", null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")
    description = models.CharField(max_length=200)
    period = models.DateField(null=True, blank=True, help_text="First day of the billed month")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_reason = models.CharField(max_length=100, blank=True)
    due_date = models.DateField(db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UNPAID, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-due_date"]
        constraints = [
            models.UniqueConstraint(fields=["student", "group", "period"], name="one_invoice_per_group_month"),
            models.CheckConstraint(condition=models.Q(amount__gte=0), name="invoice_amount_non_negative"),
        ]

    def __str__(self):
        return f"{self.student} – {self.description}"

    @property
    def total(self):
        return max(self.amount - self.discount, Decimal("0"))

    @property
    def paid(self):
        return self.payments.filter(is_refund=False).aggregate(s=Sum("amount"))["s"] or Decimal("0")

    @property
    def balance(self):
        return max(self.total - self.paid, Decimal("0"))

    def refresh_status(self):
        if self.status == self.Status.VOID:
            return
        paid = self.paid
        self.status = (
            self.Status.PAID if paid >= self.total else self.Status.PARTIAL if paid > 0 else self.Status.UNPAID
        )
        self.save(update_fields=["status"])


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", _("Cash")
        CARD = "card", _("Card")
        FAWRY = "fawry", _("Fawry")
        INSTAPAY = "instapay", _("InstaPay")
        WALLET = "wallet", _("Mobile wallet")

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(max_length=100, blank=True, help_text="Gateway / transfer reference")
    receipt_number = models.CharField(max_length=30, unique=True, editable=False)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    is_refund = models.BooleanField(default=False)
    paid_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-paid_at"]
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_amount_positive")]

    def __str__(self):
        return f"{self.receipt_number} {self.amount}"
