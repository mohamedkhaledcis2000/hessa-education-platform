import secrets

from apps.common.files import DownloadPathMixin

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import AuditLog, Branch, ParentProfile, Role, StudentProfile, TeacherProfile, User


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "name", "address", "phone", "is_active"]


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "full_name", "email", "phone",
            "role", "preferred_language", "whatsapp_opt_in", "branch", "is_active",
        ]
        read_only_fields = ["id", "full_name"]

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class MeSerializer(UserSerializer):
    children = serializers.SerializerMethodField()
    student_id = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ["children", "student_id"]
        read_only_fields = ["id", "username", "role", "branch", "is_active", "full_name"]

    def get_children(self, obj):
        if obj.role != Role.PARENT or not hasattr(obj, "parent_profile"):
            return []
        return [
            {"id": c.id, "name": str(c.user.get_full_name() or c.user.username), "student_code": c.student_code}
            for c in obj.parent_profile.children.select_related("user")
        ]

    def get_student_id(self, obj):
        return getattr(getattr(obj, "student_profile", None), "id", None)


class CreateUserMixin:
    """Creates the login account for a profile. A random first password is
    generated and returned once; it is never stored in plain text."""

    role = None

    def _create_user(self, user_data):
        password = user_data.pop("password", None) or secrets.token_urlsafe(9)
        user = User(role=self.role, **user_data)
        validate_password(password, user)
        user.set_password(password)
        user.save()
        self.initial_password = password
        return user

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if getattr(self, "initial_password", None):
            data["initial_password"] = self.initial_password
        return data


class NestedUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=10)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "full_name", "email", "phone", "password", "is_active"]
        read_only_fields = ["id"]

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class StudentSerializer(DownloadPathMixin, CreateUserMixin, serializers.ModelSerializer):
    download_base = "students"
    role = Role.STUDENT
    user = NestedUserSerializer()
    parents = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            "id", "user", "student_code", "grade", "school", "date_of_birth", "photo",
            "qr_token", "parental_consent", "notes", "parents", "groups", "created_at",
        ]
        read_only_fields = ["id", "qr_token", "created_at"]

    def get_parents(self, obj):
        return [
            {"id": p.id, "name": p.user.get_full_name(), "phone": p.user.phone, "relation": p.relation}
            for p in obj.parents.select_related("user")
        ]

    def get_groups(self, obj):
        return [
            {"id": e.group_id, "name": e.group.name, "status": e.status}
            for e in obj.enrollments.select_related("group")
        ]

    @transaction.atomic
    def create(self, validated_data):
        user = self._create_user(validated_data.pop("user"))
        return StudentProfile.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        user_data.pop("password", None)  # passwords change only via the reset endpoint
        for k, v in user_data.items():
            setattr(instance.user, k, v)
        instance.user.save()
        return super().update(instance, validated_data)


class ParentSerializer(CreateUserMixin, serializers.ModelSerializer):
    role = Role.PARENT
    user = NestedUserSerializer()
    children = serializers.PrimaryKeyRelatedField(many=True, queryset=StudentProfile.objects.all(), required=False)

    class Meta:
        model = ParentProfile
        fields = ["id", "user", "relation", "children"]

    @transaction.atomic
    def create(self, validated_data):
        children = validated_data.pop("children", [])
        user = self._create_user(validated_data.pop("user"))
        parent = ParentProfile.objects.create(user=user, **validated_data)
        parent.children.set(children)
        return parent

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        user_data.pop("password", None)
        for k, v in user_data.items():
            setattr(instance.user, k, v)
        instance.user.save()
        return super().update(instance, validated_data)


class TeacherSerializer(CreateUserMixin, serializers.ModelSerializer):
    role = Role.TEACHER
    user = NestedUserSerializer()

    class Meta:
        model = TeacherProfile
        fields = ["id", "user", "bio", "specialization", "pay_type", "pay_rate"]

    @transaction.atomic
    def create(self, validated_data):
        user = self._create_user(validated_data.pop("user"))
        return TeacherProfile.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        user_data.pop("password", None)
        for k, v in user_data.items():
            setattr(instance.user, k, v)
        instance.user.save()
        return super().update(instance, validated_data)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError({"old_password": "Wrong password."})
        validate_password(attrs["new_password"], user)
        return attrs


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.__str__", default=None, read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "actor", "actor_name", "action", "model", "object_id", "summary", "ip_address", "created_at"]
