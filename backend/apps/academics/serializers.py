from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import StudentProfile

from .models import Attendance, Enrollment, Group, Room, ScheduledSession, Subject, WeeklySlot


class ModelCleanMixin:
    """Runs model.clean() (clash detection) inside DRF validation."""

    def validate(self, attrs):
        attrs = super().validate(attrs)
        instance = self.Meta.model(**{k: v for k, v in attrs.items() if not isinstance(v, list)})
        if self.instance is not None:
            for field in self.Meta.model._meta.concrete_fields:
                if field.name not in attrs:
                    setattr(instance, field.attname, getattr(self.instance, field.attname))
            instance.pk = self.instance.pk
        try:
            instance.clean()
        except DjangoValidationError as e:
            raise serializers.ValidationError({"non_field_errors": e.messages})
        return attrs


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ["id", "name", "level", "description"]


class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ["id", "name", "capacity", "branch"]


class WeeklySlotSerializer(ModelCleanMixin, serializers.ModelSerializer):
    weekday_display = serializers.CharField(source="get_weekday_display", read_only=True)

    class Meta:
        model = WeeklySlot
        fields = ["id", "group", "weekday", "weekday_display", "start_time", "end_time"]


class GroupSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.__str__", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    room_name = serializers.CharField(source="room.name", default=None, read_only=True)
    active_count = serializers.IntegerField(read_only=True)
    waitlist_count = serializers.SerializerMethodField()
    slots = WeeklySlotSerializer(many=True, read_only=True)

    class Meta:
        model = Group
        fields = [
            "id", "name", "subject", "subject_name", "teacher", "teacher_name", "room", "room_name",
            "branch", "capacity", "active_count", "waitlist_count", "pricing_type", "price",
            "online_link", "start_date", "end_date", "is_active", "slots",
        ]

    def get_teacher_name(self, obj):
        return obj.teacher.get_full_name() if obj.teacher else None

    def get_waitlist_count(self, obj):
        return obj.enrollments.filter(status=Enrollment.Status.WAITLISTED).count()

    def validate_teacher(self, value):
        if value and value.role != "teacher":
            raise serializers.ValidationError("Selected user is not a teacher.")
        return value


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "student", "student_name", "group", "group_name", "status", "discount_percent", "enrolled_at"]
        read_only_fields = ["status", "enrolled_at"]
        validators = []  # duplicates are handled by the enroll() service


class SessionSerializer(ModelCleanMixin, serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    subject_name = serializers.CharField(source="group.subject.__str__", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    room_name = serializers.CharField(source="room.name", default=None, read_only=True)
    online_link = serializers.CharField(source="group.online_link", read_only=True)

    class Meta:
        model = ScheduledSession
        fields = [
            "id", "group", "group_name", "subject_name", "teacher_name", "date", "start_time", "end_time",
            "room", "room_name", "online_link", "status", "topic", "note",
        ]

    def get_teacher_name(self, obj):
        return obj.group.teacher.get_full_name() if obj.group.teacher else None


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    group_name = serializers.CharField(source="session.group.name", read_only=True)
    date = serializers.DateField(source="session.date", read_only=True)

    class Meta:
        model = Attendance
        fields = [
            "id", "session", "student", "student_name", "group_name", "date", "status",
            "method", "check_in_time", "parent_notified",
        ]
        read_only_fields = ["method", "check_in_time", "parent_notified"]


class BulkAttendanceItem(serializers.Serializer):
    student = serializers.PrimaryKeyRelatedField(queryset=StudentProfile.objects.all())
    status = serializers.ChoiceField(choices=Attendance.Status.choices)


class BulkAttendanceSerializer(serializers.Serializer):
    records = BulkAttendanceItem(many=True)


class QRCheckInSerializer(serializers.Serializer):
    qr_token = serializers.UUIDField()
    session = serializers.PrimaryKeyRelatedField(queryset=ScheduledSession.objects.all(), required=False)
