from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import PARENT_CHANNELS, notify, parents_of

from .models import Attendance, Enrollment, Group, ScheduledSession


@transaction.atomic
def enroll(student, group, discount_percent=0):
    """Enroll a student; if the group is full they go on the waiting list."""
    group = Group.objects.select_for_update().get(pk=group.pk)
    existing = Enrollment.objects.filter(student=student, group=group).first()
    if existing and existing.status != Enrollment.Status.DROPPED:
        return existing
    status = Enrollment.Status.ACTIVE if group.seats_left > 0 else Enrollment.Status.WAITLISTED
    if existing:
        existing.status = status
        existing.discount_percent = discount_percent
        existing.save()
        return existing
    return Enrollment.objects.create(student=student, group=group, status=status, discount_percent=discount_percent)


@transaction.atomic
def drop(enrollment):
    """Drop a student and move the first person on the waiting list in."""
    was_active = enrollment.status == Enrollment.Status.ACTIVE
    enrollment.status = Enrollment.Status.DROPPED
    enrollment.save()
    promoted = None
    if was_active:
        promoted = (
            Enrollment.objects.select_for_update()
            .filter(group=enrollment.group, status=Enrollment.Status.WAITLISTED)
            .order_by("enrolled_at")
            .first()
        )
        if promoted:
            promoted.status = Enrollment.Status.ACTIVE
            promoted.save()
    return promoted


def generate_sessions(group, start_date, end_date):
    """Create sessions from the group's weekly slots, skipping ones that exist."""
    created = []
    day = start_date
    slots = list(group.slots.all())
    while day <= end_date:
        for slot in slots:
            if slot.weekday != day.weekday():
                continue
            obj, was_created = ScheduledSession.objects.get_or_create(
                group=group, date=day, start_time=slot.start_time,
                defaults={"end_time": slot.end_time, "room": group.room},
            )
            if was_created:
                created.append(obj)
        day += timedelta(days=1)
    return created


def cancel_session(session, reason=""):
    session.status = ScheduledSession.Status.CANCELLED
    session.note = reason[:255]
    session.save()
    users = []
    for e in session.group.enrollments.filter(status=Enrollment.Status.ACTIVE).select_related("student__user"):
        users.append(e.student.user)
        users.extend(parents_of(e.student))
    notify(
        users, Notification.Kind.SCHEDULE,
        f"Session cancelled: {session.group.name}",
        f"The session on {session.date:%d/%m} at {session.start_time:%H:%M} is cancelled. {reason}".strip(),
        channels=PARENT_CHANNELS,
    )


def record_attendance(session, student, status, method=Attendance.Method.MANUAL, recorded_by=None):
    """Save one attendance mark and alert parents on absence or late arrival."""
    record, _ = Attendance.objects.update_or_create(
        session=session, student=student,
        defaults={
            "status": status,
            "method": method,
            "recorded_by": recorded_by,
            "check_in_time": timezone.now() if status in (Attendance.Status.PRESENT, Attendance.Status.LATE) else None,
        },
    )
    if status in (Attendance.Status.ABSENT, Attendance.Status.LATE) and not record.parent_notified:
        name = student.user.get_full_name() or student.user.username
        kind = Notification.Kind.ABSENCE if status == Attendance.Status.ABSENT else Notification.Kind.LATE
        verb = "was absent from" if status == Attendance.Status.ABSENT else "arrived late to"
        notify(
            parents_of(student), kind,
            f"{name}: {status}",
            f"{name} {verb} {session.group.name} on {session.date:%d/%m/%Y} ({session.start_time:%H:%M}).",
            channels=PARENT_CHANNELS,
        )
        record.parent_notified = True
        record.save(update_fields=["parent_notified"])
    return record
