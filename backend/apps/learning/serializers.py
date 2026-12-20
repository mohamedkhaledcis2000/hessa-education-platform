from rest_framework import serializers

from apps.common.files import DownloadPathMixin

from .models import Assignment, Material, Submission


class SubmissionSerializer(DownloadPathMixin, serializers.ModelSerializer):
    download_base = "submissions"
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id", "assignment", "assignment_title", "student", "student_name", "text_answer", "file",
            "status", "submitted_at", "grade", "feedback", "feedback_audio", "graded_at",
        ]
        read_only_fields = ["student", "status", "submitted_at", "grade", "feedback", "feedback_audio", "graded_at"]


class AssignmentSerializer(DownloadPathMixin, serializers.ModelSerializer):
    download_base = "assignments"
    group_name = serializers.CharField(source="group.name", read_only=True)
    subject_name = serializers.CharField(source="group.subject.name", read_only=True)
    teacher_name = serializers.CharField(source="teacher.get_full_name", default=None, read_only=True)
    submitted_count = serializers.SerializerMethodField()
    my_status = serializers.SerializerMethodField()

    class Meta:
        model = Assignment
        fields = [
            "id", "group", "group_name", "subject_name", "teacher", "teacher_name", "title", "instructions",
            "attachment", "due_at", "max_grade", "created_at", "submitted_count", "my_status",
        ]
        read_only_fields = ["teacher", "created_at"]

    def get_submitted_count(self, obj):
        return obj.submissions.count()

    def get_my_status(self, obj):
        """For student/parent views: status per child, e.g. {"12": {"status": "graded", "grade": 9}}"""
        ids = self.context.get("student_ids")
        if not ids:
            return None
        from .services import task_status

        subs = {s.student_id: s for s in obj.submissions.all() if s.student_id in ids}
        return {
            str(sid): {
                "status": task_status(obj, subs.get(sid)),
                "grade": subs[sid].grade if sid in subs else None,
                "feedback": subs[sid].feedback if sid in subs else "",
                "submission_id": subs[sid].id if sid in subs else None,
            }
            for sid in ids
        }


class GradeSerializer(serializers.Serializer):
    grade = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=0)
    feedback = serializers.CharField(required=False, allow_blank=True)
    feedback_audio = serializers.FileField(required=False)


class MaterialSerializer(DownloadPathMixin, serializers.ModelSerializer):
    download_base = "materials"
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = Material
        fields = ["id", "group", "group_name", "title", "file", "video_url", "paid_only", "created_at"]
        read_only_fields = ["created_at"]
