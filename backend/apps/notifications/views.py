from django.db.models import Q
from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.academics.models import Enrollment
from apps.accounts.models import Role, User
from apps.common.permissions import StaffWriteOthersRead

from .models import Announcement, Notification
from .services import PARENT_CHANNELS, notify


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "body", "created_at", "read_at"]


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = ["id", "title", "body", "audience", "group", "created_at"]

    def validate(self, attrs):
        if attrs.get("audience") == Announcement.Audience.GROUP and not attrs.get("group"):
            raise serializers.ValidationError({"group": "Choose the group."})
        return attrs


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """The signed-in user's own inbox (in-app channel)."""

    serializer_class = NotificationSerializer
    filterset_fields = ["kind"]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user, channel=Notification.Channel.IN_APP)

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        return Response({"count": self.get_queryset().filter(read_at__isnull=True).count()})

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        self.get_queryset().filter(pk=pk).update(read_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["post"])
    def read_all(self, request):
        self.get_queryset().filter(read_at__isnull=True).update(read_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)


def _audience_users(a):
    users = User.objects.filter(is_active=True)
    if a.audience == Announcement.Audience.PARENTS:
        return users.filter(role=Role.PARENT)
    if a.audience == Announcement.Audience.STUDENTS:
        return users.filter(role=Role.STUDENT)
    if a.audience == Announcement.Audience.TEACHERS:
        return users.filter(role=Role.TEACHER)
    if a.audience == Announcement.Audience.GROUP:
        active = Q(student_profile__enrollments__group=a.group, student_profile__enrollments__status=Enrollment.Status.ACTIVE)
        parents = Q(parent_profile__children__enrollments__group=a.group,
                    parent_profile__children__enrollments__status=Enrollment.Status.ACTIVE)
        return users.filter(active | parents).distinct()
    return users.exclude(role__in=[Role.OWNER, Role.ADMIN])


class AnnouncementViewSet(viewsets.ModelViewSet):
    serializer_class = AnnouncementSerializer
    permission_classes = [StaffWriteOthersRead]
    queryset = Announcement.objects.all()
    http_method_names = ["get", "post", "delete"]

    def perform_create(self, serializer):
        a = serializer.save(created_by=self.request.user)
        notify(_audience_users(a), Notification.Kind.ANNOUNCEMENT, a.title, a.body, channels=PARENT_CHANNELS)
