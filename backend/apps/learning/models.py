import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import StudentProfile
from apps.common.validators import validate_upload


def upload_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"{instance._meta.model_name}/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{ext}"


class Assignment(models.Model):
    group = models.ForeignKey("academics.Group", on_delete=models.CASCADE, related_name="assignments")
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="assignments")
    title = models.CharField(max_length=200)
    instructions = models.TextField(blank=True)
    attachment = models.FileField(upload_to=upload_path, blank=True, validators=[validate_upload])
    due_at = models.DateTimeField(db_index=True)
    max_grade = models.DecimalField(max_digits=6, decimal_places=2, default=10)
    late_alert_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-due_at"]

    def __str__(self):
        return self.title

    @property
    def is_past_due(self):
        return timezone.now() > self.due_at


class Submission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", _("Submitted")
        LATE = "late", _("Submitted late")
        GRADED = "graded", _("Graded")

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="submissions")
    text_answer = models.TextField(blank=True)
    file = models.FileField(upload_to=upload_path, blank=True, validators=[validate_upload])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUBMITTED)
    submitted_at = models.DateTimeField(auto_now=True)
    grade = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    feedback_audio = models.FileField(upload_to=upload_path, blank=True, validators=[validate_upload])
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("assignment", "student")]
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.student} – {self.assignment}"


class Material(models.Model):
    """PDFs, notes and recorded lessons shared with a group."""

    group = models.ForeignKey("academics.Group", on_delete=models.CASCADE, related_name="materials")
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=upload_path, blank=True, validators=[validate_upload])
    video_url = models.URLField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    paid_only = models.BooleanField(default=True, help_text="Hide from students with overdue fees")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
