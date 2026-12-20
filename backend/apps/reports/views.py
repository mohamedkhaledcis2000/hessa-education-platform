from datetime import date, datetime, time, timedelta

from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Attendance, Enrollment, Group, ScheduledSession
from apps.accounts.models import StudentProfile
from apps.common.permissions import IsCenterStaff, IsOwner
from apps.finance.models import Invoice, Payment


def day_range(start, end=None):
    """Aware datetimes covering local days start..end (inclusive). Range filters
    work on every database; MySQL's __date lookups need timezone tables."""
    end = end or start
    tz = timezone.get_current_timezone()
    lo = timezone.make_aware(datetime.combine(start, time.min), tz)
    hi = timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min), tz)
    return lo, hi


def paid_between(start, end=None):
    lo, hi = day_range(start, end)
    return Payment.objects.filter(paid_at__gte=lo, paid_at__lt=hi, is_refund=False)


def _parse_date(value, default):
    try:
        return date.fromisoformat(value) if value else default
    except ValueError:
        return default


class DashboardView(APIView):
    """Numbers for the staff home screen."""

    permission_classes = [IsCenterStaff]

    def get(self, request):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        payments_today = paid_between(today)
        month_payments = paid_between(month_start, today)
        open_invoices = Invoice.objects.filter(status__in=[Invoice.Status.UNPAID, Invoice.Status.PARTIAL])
        overdue = open_invoices.filter(due_date__lt=today)
        att = Attendance.objects.filter(session__date__gte=today - timedelta(days=30))
        att_total = att.count()
        att_present = att.filter(status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE]).count()

        revenue_trend = []
        for i in range(5, -1, -1):
            y, mo = divmod(month_start.year * 12 + month_start.month - 1 - i, 12)
            m = date(y, mo + 1, 1)
            nxt = (m + timedelta(days=32)).replace(day=1)
            total = paid_between(m, nxt - timedelta(days=1)).aggregate(s=Sum("amount"))["s"] or 0
            revenue_trend.append({"month": f"{m:%Y-%m}", "total": total})

        return Response({
            "students": StudentProfile.objects.filter(user__is_active=True).count(),
            "active_enrollments": Enrollment.objects.filter(status=Enrollment.Status.ACTIVE).count(),
            "waitlisted": Enrollment.objects.filter(status=Enrollment.Status.WAITLISTED).count(),
            "groups": Group.objects.filter(is_active=True).count(),
            "sessions_today": ScheduledSession.objects.filter(date=today).exclude(
                status=ScheduledSession.Status.CANCELLED).count(),
            "cash_today": payments_today.aggregate(s=Sum("amount"))["s"] or 0,
            "revenue_month": month_payments.aggregate(s=Sum("amount"))["s"] or 0,
            "overdue_count": overdue.count(),
            "overdue_amount": sum((i.balance for i in overdue.prefetch_related("payments")), 0),
            "attendance_rate_30d": round(100 * att_present / att_total, 1) if att_total else None,
            "revenue_trend": revenue_trend,
        })


class DailyCashReport(APIView):
    permission_classes = [IsCenterStaff]

    def get(self, request):
        day = _parse_date(request.query_params.get("date"), timezone.localdate())
        payments = paid_between(day).select_related(
            "invoice__student__user", "received_by")
        by_method = payments.values("method").annotate(total=Sum("amount"), count=Count("id")).order_by("method")
        return Response({
            "date": day,
            "total": payments.aggregate(s=Sum("amount"))["s"] or 0,
            "by_method": list(by_method),
            "payments": [
                {
                    "receipt_number": p.receipt_number,
                    "student": p.invoice.student.user.get_full_name(),
                    "description": p.invoice.description,
                    "amount": p.amount,
                    "method": p.method,
                    "received_by": str(p.received_by) if p.received_by else None,
                    "time": timezone.localtime(p.paid_at).strftime("%H:%M"),
                }
                for p in payments
            ],
        })


class AttendanceByGroupReport(APIView):
    permission_classes = [IsCenterStaff]

    def get(self, request):
        today = timezone.localdate()
        start = _parse_date(request.query_params.get("from"), today - timedelta(days=30))
        end = _parse_date(request.query_params.get("to"), today)
        rows = (
            Attendance.objects.filter(session__date__range=(start, end))
            .values("session__group", "session__group__name")
            .annotate(
                total=Count("id"),
                present=Count("id", filter=Q(status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE])),
                absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
            )
            .order_by("session__group__name")
        )
        return Response([
            {
                "group": r["session__group"],
                "group_name": r["session__group__name"],
                "total": r["total"],
                "present": r["present"],
                "absent": r["absent"],
                "rate": round(100 * r["present"] / r["total"], 1) if r["total"] else None,
            }
            for r in rows
        ])


class EnrollmentReport(APIView):
    permission_classes = [IsCenterStaff]

    def get(self, request):
        rows = (
            Group.objects.filter(is_active=True)
            .annotate(
                active=Count("enrollments", filter=Q(enrollments__status=Enrollment.Status.ACTIVE)),
                waitlisted=Count("enrollments", filter=Q(enrollments__status=Enrollment.Status.WAITLISTED)),
            )
            .values("id", "name", "subject__name", "capacity", "active", "waitlisted")
        )
        return Response(list(rows))


class UnpaidFeesReport(APIView):
    permission_classes = [IsCenterStaff]

    def get(self, request):
        invoices = Invoice.objects.filter(
            status__in=[Invoice.Status.UNPAID, Invoice.Status.PARTIAL]
        ).select_related("student__user").prefetch_related("payments", "student__parents__user")
        return Response([
            {
                "invoice": i.id,
                "student": i.student.user.get_full_name(),
                "student_code": i.student.student_code,
                "parent_phone": next((p.user.phone for p in i.student.parents.all() if p.user.phone), ""),
                "description": i.description,
                "balance": i.balance,
                "due_date": i.due_date,
                "days_overdue": max((timezone.localdate() - i.due_date).days, 0),
            }
            for i in invoices
        ])


class TeacherHoursReport(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        today = timezone.localdate()
        start = _parse_date(request.query_params.get("from"), today.replace(day=1))
        end = _parse_date(request.query_params.get("to"), today)
        rows = (
            ScheduledSession.objects.filter(date__range=(start, end), status=ScheduledSession.Status.DONE)
            .values("group__teacher", "group__teacher__first_name", "group__teacher__last_name")
            .annotate(sessions=Count("id"))
        )
        return Response(list(rows))
