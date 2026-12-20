from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Channel(models.TextChoices):
        IN_APP = "in_app", "In app"
        PUSH = "push", "Push"
        WHATSAPP = "whatsapp", "WhatsApp"
        SMS = "sms", "SMS"

    class Kind(models.TextChoices):
        ABSENCE = "absence", "Absence"
        LATE = "late", "Late arrival"
        FEES_DUE = "fees_due", "Fees due"
        PAYMENT = "payment", "Payment received"
        SCHEDULE = "schedule", "Schedule change"
        ASSIGNMENT_NEW = "assignment_new", "New assignment"
        ASSIGNMENT_DUE = "assignment_due", "Assignment due soon"
        ASSIGNMENT_GRADED = "assignment_graded", "Assignment graded"
        ASSIGNMENT_LATE = "assignment_late", "Missed assignment"
        ANNOUNCEMENT = "announcement", "Announcement"

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.IN_APP)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=150)
    body = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "read_at"])]

    def __str__(self):
        return f"{self.kind} → {self.recipient}"


class Announcement(models.Model):
    class Audience(models.TextChoices):
        ALL = "all", "Everyone"
        PARENTS = "parents", "Parents"
        STUDENTS = "students", "Students"
        TEACHERS = "teachers", "Teachers"
        GROUP = "group", "One group"

    title = models.CharField(max_length=150)
    body = models.TextField()
    audience = models.CharField(max_length=10, choices=Audience.choices, default=Audience.ALL)
    group = models.ForeignKey("academics.Group", null=True, blank=True, on_delete=models.CASCADE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
