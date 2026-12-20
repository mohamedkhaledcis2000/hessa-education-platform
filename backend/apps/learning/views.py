from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.academics.models import Enrollment
from apps.accounts.models import Role
from apps.common.files import serve_file
from apps.common.audit import AuditedViewSetMixin, log_action
from apps.common.permissions import StaffOrTeacherWrite
from apps.common.scoping import scope_by_student, visible_group_filter, visible_student_ids
from apps.finance.models import Invoice

from . import services
from .models import Assignment, Material, Submission
from .serializers import AssignmentSerializer, GradeSerializer, MaterialSerializer, SubmissionSerializer


def _own_group_check(user, group):
    if user.role == Role.TEACHER and group.teacher_id != user.id:
        raise PermissionDenied("You do not teach this group.")


class AssignmentViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    DOWNLOAD_FIELDS = {"attachment"}
    serializer_class = AssignmentSerializer
    permission_classes = [StaffOrTeacherWrite]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = {"group": ["exact"], "due_at": ["gte", "lte"]}
    search_fields = ["title"]

    def get_queryset(self):
        qs = Assignment.objects.select_related("group__subject", "teacher").prefetch_related("submissions")
        return qs.filter(**visible_group_filter(self.request.user, "group__")).distinct()

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        if user.is_authenticated and user.role in (Role.STUDENT, Role.PARENT):
            ctx["student_ids"] = list(visible_student_ids(user))
        return ctx

    def perform_create(self, serializer):
        _own_group_check(self.request.user, serializer.validated_data["group"])
        assignment = serializer.save(teacher=self.request.user if self.request.user.role == Role.TEACHER else None)
        log_action("create", assignment)
        services.announce_assignment(assignment)

    def perform_update(self, serializer):
        _own_group_check(self.request.user, serializer.instance.group)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        _own_group_check(self.request.user, instance.group)
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser, JSONParser],
            permission_classes=[IsAuthenticated])
    def submit(self, request, pk=None):
        """Student hands in work (photo, PDF or typed answer). Allowed again until graded."""
        if request.user.role != Role.STUDENT:
            raise PermissionDenied("Only students submit work.")
        assignment = self.get_object()
        student = request.user.student_profile
        existing = assignment.submissions.filter(student=student).first()
        if existing and existing.status == Submission.Status.GRADED:
            raise serializers.ValidationError("This task is already graded.")
        text = request.data.get("text_answer", "")
        file = request.FILES.get("file")
        if not text and not file:
            raise serializers.ValidationError("Add a file or a typed answer.")
        s = SubmissionSerializer(data={"assignment": assignment.id, "text_answer": text, **({"file": file} if file else {})})
        s.is_valid(raise_exception=True)  # runs the upload validators
        sub = services.submit(assignment, student, text, file)
        return Response(SubmissionSerializer(sub).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def submissions(self, request, pk=None):
        assignment = self.get_object()
        if request.user.role not in (Role.OWNER, Role.ADMIN, Role.TEACHER):
            raise PermissionDenied()
        _own_group_check(request.user, assignment.group)
        subs = {s.student_id: s for s in assignment.submissions.select_related("student__user")}
        rows = []
        for e in Enrollment.objects.filter(group=assignment.group, status=Enrollment.Status.ACTIVE).select_related("student__user"):
            sub = subs.get(e.student_id)
            rows.append({
                "student": e.student_id,
                "student_name": e.student.user.get_full_name(),
                "status": services.task_status(assignment, sub),
                "submission": SubmissionSerializer(sub, context={"request": request}).data if sub else None,
            })
        return Response(rows)

    @action(detail=True, methods=["get"], url_path=r"download/(?P<field>[a-z_]+)", permission_classes=[IsAuthenticated])
    def download(self, request, pk=None, field=None):
        if field not in self.DOWNLOAD_FIELDS:
            raise PermissionDenied()
        return serve_file(getattr(self.get_object(), field))

class SubmissionViewSet(viewsets.ReadOnlyModelViewSet):
    DOWNLOAD_FIELDS = {"file", "feedback_audio"}
    serializer_class = SubmissionSerializer
    filterset_fields = ["assignment", "student", "status"]

    def get_queryset(self):
        qs = Submission.objects.select_related("assignment__group", "student__user")
        if self.request.user.role == Role.TEACHER:
            return qs.filter(assignment__group__teacher=self.request.user)
        return scope_by_student(qs, self.request.user)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser, JSONParser])
    def grade(self, request, pk=None):
        sub = self.get_object()
        if request.user.role not in (Role.OWNER, Role.ADMIN, Role.TEACHER):
            raise PermissionDenied()
        _own_group_check(request.user, sub.assignment.group)
        s = GradeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if s.validated_data["grade"] > sub.assignment.max_grade:
            raise serializers.ValidationError({"grade": f"Maximum is {sub.assignment.max_grade}."})
        services.grade(sub, s.validated_data["grade"], s.validated_data.get("feedback", ""),
                       s.validated_data.get("feedback_audio"))
        log_action("grade", sub)
        return Response(SubmissionSerializer(sub).data)

    @action(detail=True, methods=["get"], url_path=r"download/(?P<field>[a-z_]+)", permission_classes=[IsAuthenticated])
    def download(self, request, pk=None, field=None):
        if field not in self.DOWNLOAD_FIELDS:
            raise PermissionDenied()
        return serve_file(getattr(self.get_object(), field))

class MaterialViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    DOWNLOAD_FIELDS = {"file"}
    serializer_class = MaterialSerializer
    permission_classes = [StaffOrTeacherWrite]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["group"]

    def get_queryset(self):
        user = self.request.user
        qs = Material.objects.select_related("group").filter(**visible_group_filter(user, "group__")).distinct()
        if user.role == Role.STUDENT:
            # Materials marked paid-only are hidden while the student has overdue fees.
            overdue = Invoice.objects.filter(
                student__user=user, status__in=[Invoice.Status.UNPAID, Invoice.Status.PARTIAL],
                due_date__lt=timezone.localdate(),
            ).exists()
            if overdue:
                qs = qs.filter(paid_only=False)
        return qs

    def perform_create(self, serializer):
        _own_group_check(self.request.user, serializer.validated_data["group"])
        obj = serializer.save(uploaded_by=self.request.user)
        log_action("create", obj)

    @action(detail=True, methods=["get"], url_path=r"download/(?P<field>[a-z_]+)", permission_classes=[IsAuthenticated])
    def download(self, request, pk=None, field=None):
        if field not in self.DOWNLOAD_FIELDS:
            raise PermissionDenied()
        return serve_file(getattr(self.get_object(), field))
