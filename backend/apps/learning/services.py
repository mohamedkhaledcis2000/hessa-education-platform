from datetime import timedelta

from django.utils import timezone

from apps.academics.models import Enrollment
from apps.notifications.models import Notification
from apps.notifications.services import PARENT_CHANNELS, notify, parents_of

from .models import Assignment, Submission


def task_status(assignment, submission):
    """The status a student/parent sees: not_started, submitted, late, missed or graded."""
    if submission is None:
        return "missed" if assignment.is_past_due else "not_started"
    return submission.status


def _active_students(group):
    return [
        e.student
        for e in Enrollment.objects.filter(group=group, status=Enrollment.Status.ACTIVE).select_related("student__user")
    ]


def announce_assignment(assignment):
    students = _active_students(assignment.group)
    notify(
        [s.user for s in students], Notification.Kind.ASSIGNMENT_NEW,
        f"New task: {assignment.title}",
        f"{assignment.group.name} – due {timezone.localtime(assignment.due_at):%d/%m %H:%M}.",
    )
    notify(
        [p for s in students for p in parents_of(s)], Notification.Kind.ASSIGNMENT_NEW,
        f"New task for your child: {assignment.title}",
        f"{assignment.group.name} – due {timezone.localtime(assignment.due_at):%d/%m %H:%M}.",
        channels=(Notification.Channel.IN_APP, Notification.Channel.PUSH),
    )


def submit(assignment, student, text_answer="", file=None):
    status = Submission.Status.LATE if assignment.is_past_due else Submission.Status.SUBMITTED
    sub, _ = Submission.objects.update_or_create(
        assignment=assignment, student=student,
        defaults={"text_answer": text_answer, "status": status, **({"file": file} if file else {})},
    )
    return sub


def grade(submission, grade_value, feedback="", feedback_audio=None):
    submission.grade = grade_value
    submission.feedback = feedback
    if feedback_audio:
        submission.feedback_audio = feedback_audio
    submission.status = Submission.Status.GRADED
    submission.graded_at = timezone.now()
    submission.save()
    title = f"Graded: {submission.assignment.title}"
    body = f"Grade {grade_value}/{submission.assignment.max_grade}."
    notify([submission.student.user], Notification.Kind.ASSIGNMENT_GRADED, title, body)
    notify(parents_of(submission.student), Notification.Kind.ASSIGNMENT_GRADED, title, body,
           channels=(Notification.Channel.IN_APP, Notification.Channel.PUSH))
    return submission


def run_assignment_reminders():
    """Run every hour (cron / scheduler):
    - 24 h before the deadline, remind students who have not submitted;
    - after the deadline, alert parents of students who missed it."""
    now = timezone.now()
    reminded = alerted = 0
    window = Assignment.objects.filter(due_at__gt=now, due_at__lte=now + timedelta(hours=24))
    for a in window:
        done = set(a.submissions.values_list("student_id", flat=True))
        todo = [s.user for s in _active_students(a.group) if s.id not in done]
        already = set(Notification.objects.filter(
            kind=Notification.Kind.ASSIGNMENT_DUE, title__endswith=a.title, recipient__in=todo
        ).values_list("recipient_id", flat=True))
        todo = [u for u in todo if u.id not in already]
        notify(todo, Notification.Kind.ASSIGNMENT_DUE, f"Due tomorrow: {a.title}", f"{a.group.name}")
        reminded += len(todo)
    for a in Assignment.objects.filter(due_at__lte=now, late_alert_sent=False):
        done = set(a.submissions.values_list("student_id", flat=True))
        for s in _active_students(a.group):
            if s.id in done:
                continue
            name = s.user.get_full_name() or s.user.username
            notify(parents_of(s), Notification.Kind.ASSIGNMENT_LATE,
                   f"Missed task: {a.title}", f"{name} did not submit '{a.title}' ({a.group.name}).",
                   channels=PARENT_CHANNELS)
            alerted += 1
        a.late_alert_sent = True
        a.save(update_fields=["late_alert_sent"])
    return reminded, alerted
