from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Branch, StudentProfile


class Subject(models.Model):
    name = models.CharField(max_length=100)
    level = models.CharField(max_length=60, blank=True, help_text="Grade or level, e.g. Grade 9, B1")
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name", "level"]
        unique_together = [("name", "level")]

    def __str__(self):
        return f"{self.name} {self.level}".strip()


class Room(models.Model):
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.CASCADE, related_name="rooms")
    name = models.CharField(max_length=60)
    capacity = models.PositiveIntegerField(default=20)

    class Meta:
        ordering = ["name"]
        unique_together = [("branch", "name")]

    def __str__(self):
        return self.name


class Group(models.Model):
    class PricingType(models.TextChoices):
        MONTHLY = "monthly", _("Monthly")
        PER_SESSION = "per_session", _("Per session")
        PER_COURSE = "per_course", _("Per course")

    name = models.CharField(max_length=100)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="groups")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="teaching_groups", limit_choices_to={"role": "teacher"},
    )
    room = models.ForeignKey(Room, null=True, blank=True, on_delete=models.SET_NULL, related_name="groups")
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL, related_name="groups")
    capacity = models.PositiveIntegerField(default=20)
    pricing_type = models.CharField(max_length=12, choices=PricingType.choices, default=PricingType.MONTHLY)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    online_link = models.URLField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def active_count(self):
        return self.enrollments.filter(status=Enrollment.Status.ACTIVE).count()

    @property
    def seats_left(self):
        return max(self.capacity - self.active_count, 0)


class Enrollment(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        WAITLISTED = "waitlisted", _("Waiting list")
        DROPPED = "dropped", _("Dropped")

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="enrollments")
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["enrolled_at"]
        unique_together = [("student", "group")]

    def __str__(self):
        return f"{self.student} → {self.group} ({self.status})"


def find_clashes(*, date_or_weekday, start, end, room=None, teacher=None, exclude_pk=None, model=None):
    """Return objects of `model` that overlap the given time for the same room or teacher."""
    overlap = Q(start_time__lt=end) & Q(end_time__gt=start)
    who = Q()
    if room is not None:
        who |= Q(room=room) if model is ScheduledSession else Q(group__room=room)
    if teacher is not None:
        who |= Q(group__teacher=teacher)
    if not who:
        return model.objects.none()
    if model is ScheduledSession:
        qs = model.objects.filter(date=date_or_weekday).exclude(status=ScheduledSession.Status.CANCELLED)
    else:
        qs = model.objects.filter(weekday=date_or_weekday, group__is_active=True)
    qs = qs.filter(overlap & who)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs


class WeeklySlot(models.Model):
    """The recurring timetable of a group (e.g. every Sunday 16:00-17:30)."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0, _("Monday")
        TUESDAY = 1, _("Tuesday")
        WEDNESDAY = 2, _("Wednesday")
        THURSDAY = 3, _("Thursday")
        FRIDAY = 4, _("Friday")
        SATURDAY = 5, _("Saturday")
        SUNDAY = 6, _("Sunday")

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="slots")
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ["weekday", "start_time"]

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError(_("End time must be after start time."))
        clashes = find_clashes(
            date_or_weekday=self.weekday, start=self.start_time, end=self.end_time,
            room=self.group.room, teacher=self.group.teacher, exclude_pk=self.pk, model=WeeklySlot,
        )
        if clashes.exists():
            c = clashes.first()
            raise ValidationError(_("Clashes with %(group)s at %(start)s.") % {"group": c.group, "start": c.start_time})

    def __str__(self):
        return f"{self.group} {self.get_weekday_display()} {self.start_time:%H:%M}"


class ScheduledSession(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")
        MAKEUP = "makeup", _("Make-up")

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.ForeignKey(Room, null=True, blank=True, on_delete=models.SET_NULL, related_name="sessions")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SCHEDULED)
    topic = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["date", "start_time"]

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError(_("End time must be after start time."))
        if self.status == self.Status.CANCELLED:
            return
        clashes = find_clashes(
            date_or_weekday=self.date, start=self.start_time, end=self.end_time,
            room=self.room, teacher=self.group.teacher, exclude_pk=self.pk, model=ScheduledSession,
        )
        if clashes.exists():
            c = clashes.first()
            raise ValidationError(_("Clashes with %(group)s at %(start)s.") % {"group": c.group, "start": c.start_time})

    def __str__(self):
        return f"{self.group} {self.date} {self.start_time:%H:%M}"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", _("Present")
        LATE = "late", _("Late")
        ABSENT = "absent", _("Absent")
        EXCUSED = "excused", _("Excused")

    class Method(models.TextChoices):
        QR = "qr", _("QR check-in")
        MANUAL = "manual", _("Teacher / admin")

    session = models.ForeignKey(ScheduledSession, on_delete=models.CASCADE, related_name="attendance")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=10, choices=Status.choices)
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.MANUAL)
    check_in_time = models.DateTimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    parent_notified = models.BooleanField(default=False)

    class Meta:
        unique_together = [("session", "student")]
        ordering = ["-session__date"]

    def __str__(self):
        return f"{self.student} {self.session} {self.status}"
