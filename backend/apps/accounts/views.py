import secrets

from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.common.files import serve_file
from apps.common.audit import AuditedViewSetMixin, log_action
from apps.common.permissions import IsCenterStaff, IsOwner, StaffWriteOthersRead
from apps.common.scoping import visible_student_ids

from .models import AuditLog, Branch, ParentProfile, Role, StudentProfile, TeacherProfile, User
from .serializers import (
    AuditLogSerializer, BranchSerializer, ChangePasswordSerializer, MeSerializer,
    ParentSerializer, StudentSerializer, TeacherSerializer, UserSerializer,
)


class LoginView(TokenObtainPairView):
    """JWT login, rate limited per IP to slow down password guessing."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class LogoutView(APIView):
    def post(self, request):
        try:
            RefreshToken(request.data.get("refresh")).blacklist()
        except (TokenError, TypeError):
            return Response({"detail": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    def patch(self, request):
        s = MeSerializer(request.user, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)


class ChangePasswordView(APIView):
    def post(self, request):
        s = ChangePasswordSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        request.user.set_password(s.validated_data["new_password"])
        request.user.save()
        log_action("password_change", request.user)
        return Response({"detail": "Password changed."})


class BranchViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [StaffWriteOthersRead]


class UserViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    """Staff accounts (owner and admins). Only the owner manages them."""

    serializer_class = UserSerializer
    permission_classes = [IsOwner]
    search_fields = ["username", "first_name", "last_name", "phone", "email"]
    filterset_fields = ["role", "is_active", "branch"]

    def get_queryset(self):
        return User.objects.all().order_by("username")

    @action(detail=True, methods=["post"])
    def reset_password(self, request, pk=None):
        user = self.get_object()
        password = secrets.token_urlsafe(9)
        user.set_password(password)
        user.save()
        log_action("password_reset", user)
        return Response({"initial_password": password})


class StudentViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [StaffWriteOthersRead]
    search_fields = ["student_code", "user__first_name", "user__last_name", "user__phone", "school"]
    filterset_fields = ["grade", "enrollments__group", "enrollments__group__subject"]
    ordering_fields = ["created_at", "student_code", "user__first_name"]

    def get_queryset(self):
        qs = StudentProfile.objects.select_related("user").prefetch_related("parents__user", "enrollments__group")
        ids = visible_student_ids(self.request.user)
        return qs if ids is None else qs.filter(id__in=list(ids))

    @action(detail=True, methods=["get"], url_path=r"download/photo")
    def download(self, request, pk=None):
        return serve_file(self.get_object().photo)

    @action(detail=False, methods=["get"], url_path=r"by-qr/(?P<token>[0-9a-f-]{36})", permission_classes=[IsCenterStaff])
    def by_qr(self, request, token=None):
        student = get_object_or_404(self.get_queryset(), qr_token=token)
        return Response(self.get_serializer(student).data)


class ParentViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = ParentSerializer
    permission_classes = [IsCenterStaff]
    search_fields = ["user__first_name", "user__last_name", "user__phone"]

    def get_queryset(self):
        return ParentProfile.objects.select_related("user").prefetch_related("children")


class TeacherViewSet(AuditedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = TeacherSerializer
    search_fields = ["user__first_name", "user__last_name", "specialization"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsCenterStaff()]

    def get_queryset(self):
        return TeacherProfile.objects.select_related("user")


class AuditLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = AuditLog.objects.select_related("actor")
    serializer_class = AuditLogSerializer
    permission_classes = [IsOwner]
    filterset_fields = ["action", "model", "actor"]
