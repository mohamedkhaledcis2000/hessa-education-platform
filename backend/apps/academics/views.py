from datetime import date, datetime, timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.models import Role, StudentProfile
from apps.common.audit import AuditedViewSetMixin, log_action
from apps.common.permissions import IsCenterStaff, StaffOrTeacherWrite, StaffWriteOthersRead, has_role
from apps.common.scoping import scope_by_student, visible_group_filter

from . import services
from .models import Attendance, Enrollment, Group, Room, ScheduledSession, Subject, WeeklySlot
from .serializers import (
    AttendanceSerializer, BulkAttendanceSerializer, EnrollmentSerializer, GroupSerializer,
    QRCheckInSerializer, RoomSerializer, SessionSerializer, SubjectSerializer, WeeklySlotSerializer,
)


def _check_teacher_owns(user, group):
    if user.role == Role.TEACHER and group.teacher_id != user.id:
        raise PermissionDenied("You do not teach this group.")


class SubjectViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [StaffWriteOthersRead]
    search_fields = ["name", "level"]


class RoomViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [StaffWriteOthersRead]


class GroupViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = GroupSerializer
    permission_classes = [StaffWriteOthersRead]
    search_fields = ["name", "subject__name", "teacher__first_name", "teacher__last_name"]
    filterset_fields = ["subject", "teacher", "room", "branch", "is_active"]

    def get_queryset(self):
        qs = Group.objects.select_related("subject", "teacher", "room").prefetch_related("slots")
        return qs.filter(**visible_group_filter(self.request.user)).distinct()

    @action(detail=True, methods=["post"], permission_classes=[IsCenterStaff])
    def generate_sessions(self, request, pk=None):
        group = self.get_object()
        try:
            start = date.fromisoformat(request.data.get("start_date") or str(timezone.localdate()))
            end = date.fromisoformat(request.data.get("end_date") or str(start + timedelta(days=27)))
        except ValueError:
            raise serializers.ValidationError("Dates must be YYYY-MM-DD.")
        if (end - start).days > 120:
            raise serializers.ValidationError("Generate at most 120 days at a time.")
        created = services.generate_sessions(group, start, end)
        return Response({"created": len(created)}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def roster(self, request, pk=None):
        group = self.get_object()
        enrollments = group.enrollments.select_related("student__user").order_by("status", "enrolled_at")
        if request.user.role in (Role.STUDENT, Role.PARENT):
            raise PermissionDenied()
        return Response(EnrollmentSerializer(enrollments, many=True).data)


class WeeklySlotViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = WeeklySlotSerializer
    permission_classes = [StaffWriteOthersRead]
    filterset_fields = ["group", "weekday"]

    def get_queryset(self):
        return WeeklySlot.objects.select_related("group").filter(
            **visible_group_filter(self.request.user, "group__")
        ).distinct()


class EnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnrollmentSerializer
    permission_classes = [StaffWriteOthersRead]
    filterset_fields = ["group", "student", "status"]
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        qs = Enrollment.objects.select_related("student__user", "group")
        if self.request.user.role == Role.TEACHER:
            return qs.filter(group__teacher=self.request.user)
        return scope_by_student(qs, self.request.user)

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        enrollment = services.enroll(
            s.validated_data["student"], s.validated_data["group"], s.validated_data.get("discount_percent", 0)
        )
        log_action("enroll", enrollment)
        return Response(self.get_serializer(enrollment).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        enrollment = self.get_object()
        promoted = services.drop(enrollment)
        log_action("drop", enrollment)
        return Response({"promoted": promoted.id if promoted else None})


class SessionViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = SessionSerializer
    permission_classes = [StaffOrTeacherWrite]
    filterset_fields = {"group": ["exact"], "date": ["exact", "gte", "lte"], "status": ["exact"], "room": ["exact"]}

    def get_queryset(self):
        qs = ScheduledSession.objects.select_related("group__subject", "group__teacher", "room")
        return qs.filter(**visible_group_filter(self.request.user, "group__")).distinct()

    def perform_create(self, serializer):
        _check_teacher_owns(self.request.user, serializer.validated_data["group"])
        if self.request.user.role == Role.TEACHER:
            serializer.validated_data["status"] = ScheduledSession.Status.MAKEUP
        super().perform_create(serializer)

    def perform_update(self, serializer):
        _check_teacher_owns(self.request.user, serializer.instance.group)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        if not has_role(self.request.user, Role.OWNER, Role.ADMIN):
            raise PermissionDenied()
        super().perform_destroy(instance)

    @action(detail=False, methods=["get"])
    def today(self, request):
        qs = self.get_queryset().filter(date=timezone.localdate())
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        session = self.get_object()
        if not has_role(request.user, Role.OWNER, Role.ADMIN, Role.TEACHER):
            raise PermissionDenied()
        _check_teacher_owns(request.user, session.group)
        services.cancel_session(session, str(request.data.get("reason", "")))
        log_action("cancel", session)
        return Response(self.get_serializer(session).data)

    @action(detail=True, methods=["get", "post"])
    def attendance(self, request, pk=None):
        """GET: roster with marks. POST: save many marks at once (one tap per student)."""
        session = self.get_object()
        if request.user.role in (Role.STUDENT, Role.PARENT):
            raise PermissionDenied()
        _check_teacher_owns(request.user, session.group)
        if request.method == "POST":
            s = BulkAttendanceSerializer(data=request.data)
            s.is_valid(raise_exception=True)
            enrolled = set(
                session.group.enrollments.filter(status=Enrollment.Status.ACTIVE).values_list("student_id", flat=True)
            )
            for item in s.validated_data["records"]:
                if item["student"].id not in enrolled:
                    raise serializers.ValidationError(f"Student {item['student'].id} is not in this group.")
                services.record_attendance(session, item["student"], item["status"], recorded_by=request.user)
            if session.status == ScheduledSession.Status.SCHEDULED:
                session.status = ScheduledSession.Status.DONE
                session.save(update_fields=["status"])
            log_action("attendance", session)
        marks = {a.student_id: a for a in session.attendance.all()}
        roster = []
        for e in session.group.enrollments.filter(status=Enrollment.Status.ACTIVE).select_related("student__user"):
            a = marks.get(e.student_id)
            roster.append({
                "student": e.student_id,
                "student_name": e.student.user.get_full_name(),
                "student_code": e.student.student_code,
                "status": a.status if a else None,
                "check_in_time": a.check_in_time if a else None,
            })
        return Response({"session": self.get_serializer(session).data, "roster": roster})


class AttendanceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AttendanceSerializer
    filterset_fields = {"student": ["exact"], "status": ["exact"], "session__group": ["exact"], "session__date": ["gte", "lte"]}

    def get_queryset(self):
        qs = Attendance.objects.select_related("student__user", "session__group")
        if self.request.user.role == Role.TEACHER:
            return qs.filter(session__group__teacher=self.request.user)
        return scope_by_student(qs, self.request.user)

    @action(detail=False, methods=["post"], permission_classes=[IsCenterStaff])
    def qr_checkin(self, request):
        """Door check-in: scan the student's card, mark them in today's session."""
        s = QRCheckInSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        student = get_object_or_404(StudentProfile, qr_token=s.validated_data["qr_token"])
        session = s.validated_data.get("session")
        now = timezone.localtime()
        if session is None:
            group_ids = student.enrollments.filter(status=Enrollment.Status.ACTIVE).values_list("group_id", flat=True)
            candidates = ScheduledSession.objects.filter(
                group_id__in=group_ids, date=now.date()
            ).exclude(status=ScheduledSession.Status.CANCELLED).order_by("start_time")
            # The session starting soonest (or already running) is the one to check into.
            session = next(
                (c for c in candidates if datetime.combine(now.date(), c.end_time) >= now.replace(tzinfo=None)), None
            )
            if session is None:
                return Response({"detail": "No session today for this student."}, status=status.HTTP_404_NOT_FOUND)
        start = datetime.combine(session.date, session.start_time)
        is_late = now.replace(tzinfo=None) > start + timedelta(minutes=10)
        record = services.record_attendance(
            session, student, Attendance.Status.LATE if is_late else Attendance.Status.PRESENT,
            method=Attendance.Method.QR, recorded_by=request.user,
        )
        return Response(AttendanceSerializer(record).data, status=status.HTTP_201_CREATED)
