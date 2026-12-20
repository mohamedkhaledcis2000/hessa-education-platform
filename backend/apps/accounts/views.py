import secrets

from django.utils import timezone

from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.common.files import serve_file
from apps.common.audit import AuditedViewSetMixin, log_action
from apps.common.permissions import IsCenterStaff, IsOwner, StaffWriteOthersRead
from apps.common.scoping import visible_student_ids

from . import otp
from .middleware import client_ip
from .phone import mask_phone, normalize_phone
from .models import AuditLog, Branch, ParentProfile, Role, StudentProfile, TeacherProfile, User
from .serializers import (
    AuditLogSerializer, BranchSerializer, ChangePasswordSerializer, MeSerializer,
    ParentSerializer, StudentSerializer, TeacherSerializer, UserSerializer,
)


class LoginView(TokenObtainPairView):
    """JWT login with username or email, rate limited per IP to slow down password guessing."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        ident = str(request.data.get("username", "")).strip()
        if "@" in ident:
            match = User.objects.filter(email__iexact=ident, is_active=True).first()
            data = {"username": match.username if match else ident, "password": request.data.get("password", "")}
            serializer = self.get_serializer(data=data)
            try:
                serializer.is_valid(raise_exception=True)
            except TokenError as e:
                raise InvalidToken(e.args[0])
            return Response(serializer.validated_data)
        return super().post(request, *args, **kwargs)


def _account_card(user):
    """What the 'How would you like to continue?' screen shows for each account."""
    detail = ""
    if user.role == Role.PARENT and hasattr(user, "parent_profile"):
        detail = " & ".join(c.user.first_name for c in user.parent_profile.children.select_related("user"))
    elif user.role == Role.TEACHER:
        detail = f"{user.teaching_groups.filter(is_active=True).count()} groups"
    elif user.role == Role.STUDENT and hasattr(user, "student_profile"):
        detail = user.student_profile.grade
    return {"id": user.id, "role": user.role, "name": user.get_full_name() or user.username, "detail": detail}


class OTPRequestView(APIView):
    """Step 1 – send a 6-digit code on WhatsApp to a registered mobile number."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        phone = normalize_phone(request.data.get("phone"))
        if not phone:
            return Response({"phone": ["Enter a valid mobile number."]}, status=status.HTTP_400_BAD_REQUEST)
        wait = otp.send_code(phone, ip=client_ip(request))
        # Same answer whether or not the number is registered.
        return Response({"sent_to": mask_phone(phone), "resend_in": wait})


class OTPVerifyView(APIView):
    """Step 2 – check the code; returns the accounts linked to the number and a short-lived ticket."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        phone = normalize_phone(request.data.get("phone"))
        code = str(request.data.get("code", ""))
        if not phone or not code.isdigit() or len(code) != 6 or not otp.check_code(phone, code):
            return Response({"detail": "invalid_code"}, status=status.HTTP_400_BAD_REQUEST)
        users = otp.accounts_for_phone(phone)
        return Response({"ticket": otp.make_ticket(phone, users), "accounts": [_account_card(u) for u in users]})


class OTPSelectView(APIView):
    """Step 3 – pick one of the linked accounts (student / parent / teacher) and get tokens."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        data = otp.read_ticket(str(request.data.get("ticket", "")))
        try:
            account_id = int(request.data.get("account"))
        except (TypeError, ValueError):
            account_id = None
        if not data or account_id not in data["u"]:
            return Response({"detail": "invalid_ticket"}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(id=account_id, phone=data["p"], is_active=True).first()
        if user is None:
            return Response({"detail": "invalid_ticket"}, status=status.HTTP_400_BAD_REQUEST)
        refresh = RefreshToken.for_user(user)
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        log_action("login_otp", user, actor=user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh), "user": MeSerializer(user).data})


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
