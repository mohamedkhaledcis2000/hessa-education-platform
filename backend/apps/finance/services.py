import os
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.academics.models import Enrollment, Group
from apps.notifications.models import Notification
from apps.notifications.services import PARENT_CHANNELS, notify, parents_of

from .models import Invoice, Payment

SIBLING_DISCOUNT_PERCENT = Decimal(os.environ.get("SIBLING_DISCOUNT_PERCENT", "10"))
INVOICE_DUE_DAY = int(os.environ.get("INVOICE_DUE_DAY", "5"))


def _money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def has_sibling(student):
    """True if another child of the same parent has an active enrollment."""
    return Enrollment.objects.filter(
        status=Enrollment.Status.ACTIVE,
        student__parents__in=student.parents.all(),
    ).exclude(student=student).exists()


@transaction.atomic
def generate_monthly_invoices(month: date):
    """One invoice per active enrollment in monthly-priced groups. Safe to run twice."""
    period = month.replace(day=1)
    due = period.replace(day=min(INVOICE_DUE_DAY, 28))
    created = 0
    enrollments = Enrollment.objects.filter(
        status=Enrollment.Status.ACTIVE,
        group__is_active=True,
        group__pricing_type=Group.PricingType.MONTHLY,
    ).select_related("group", "student")
    for e in enrollments:
        if Invoice.objects.filter(student=e.student, group=e.group, period=period).exists():
            continue
        percent = e.discount_percent
        reason = "Enrollment discount" if percent else ""
        if not percent and SIBLING_DISCOUNT_PERCENT and has_sibling(e.student):
            percent, reason = SIBLING_DISCOUNT_PERCENT, "Sibling offer"
        discount = _money(e.group.price * percent / 100)
        Invoice.objects.create(
            student=e.student, group=e.group, period=period, due_date=due,
            description=f"{e.group.name} – {period:%m/%Y}",
            amount=e.group.price, discount=discount, discount_reason=reason,
        )
        created += 1
    return created


def _next_receipt_number():
    today = timezone.localdate()
    prefix = f"R{today:%Y%m%d}-"
    last = Payment.objects.filter(receipt_number__startswith=prefix).order_by("-receipt_number").first()
    seq = int(last.receipt_number.split("-")[1]) + 1 if last else 1
    return f"{prefix}{seq:04d}"


@transaction.atomic
def take_payment(invoice, amount, method, received_by=None, reference=""):
    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if invoice.status == Invoice.Status.VOID:
        raise ValueError("Invoice is void.")
    amount = _money(amount)
    if amount <= 0:
        raise ValueError("Amount must be positive.")
    if amount > invoice.balance:
        raise ValueError(f"Amount is more than the balance ({invoice.balance}).")
    payment = Payment.objects.create(
        invoice=invoice, amount=amount, method=method, reference=reference,
        received_by=received_by, receipt_number=_next_receipt_number(),
    )
    invoice.refresh_status()
    notify(
        parents_of(invoice.student), Notification.Kind.PAYMENT,
        "Payment received",
        f"We received {amount} EGP for {invoice.description}. Receipt {payment.receipt_number}.",
        channels=(Notification.Channel.IN_APP, Notification.Channel.PUSH),
    )
    return payment


def send_fee_reminders():
    """Remind parents of every overdue invoice."""
    overdue = Invoice.objects.filter(
        status__in=[Invoice.Status.UNPAID, Invoice.Status.PARTIAL], due_date__lt=timezone.localdate()
    ).select_related("student__user")
    count = 0
    for inv in overdue:
        notify(
            parents_of(inv.student), Notification.Kind.FEES_DUE,
            "Fees overdue",
            f"{inv.description}: {inv.balance} EGP was due on {inv.due_date:%d/%m/%Y}.",
            channels=PARENT_CHANNELS,
        )
        count += 1
    return count
