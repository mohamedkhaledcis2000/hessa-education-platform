"""Fill an empty database with demo data so the app can be tried at once.

    python manage.py seed_demo --password "<a strong password>"

Never run this on production data.
"""
from datetime import time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.academics.models import Group, Room, Subject, WeeklySlot
from apps.academics.services import enroll, generate_sessions, record_attendance
from apps.accounts.models import Branch, ParentProfile, Role, StudentProfile, TeacherProfile, User
from apps.finance.services import generate_monthly_invoices, take_payment
from apps.learning.models import Assignment


class Command(BaseCommand):
    help = "Create demo users, groups, sessions, invoices and assignments."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Password for every demo account (min 10 chars)")

    @transaction.atomic
    def handle(self, *args, password, **opts):
        if len(password) < 10:
            raise CommandError("Use a password of at least 10 characters.")
        if not settings.DEBUG and User.objects.exists():
            raise CommandError("Refusing to seed a non-empty production database.")

        def user(username, first, last, role, phone=""):
            u, created = User.objects.get_or_create(
                username=username, defaults={"first_name": first, "last_name": last, "role": role, "phone": phone}
            )
            if created:
                u.set_password(password)
                u.save()
            return u

        branch, _ = Branch.objects.get_or_create(name="Main branch", defaults={"address": "Mansoura"})
        owner = user("owner", "Hessa", "Owner", Role.OWNER)
        owner.is_staff = owner.is_superuser = True
        owner.save()
        admin = user("reception", "Mona", "Adel", Role.ADMIN)

        teachers = []
        for uname, first, last, spec in [
            ("t.ahmed", "Ahmed", "Hassan", "Mathematics"),
            ("t.sara", "Sara", "Mahmoud", "English"),
            ("t.omar", "Omar", "Fathy", "Physics"),
        ]:
            t = user(uname, first, last, Role.TEACHER)
            TeacherProfile.objects.get_or_create(user=t, defaults={"specialization": spec, "pay_rate": 150})
            teachers.append(t)

        rooms = [Room.objects.get_or_create(branch=branch, name=f"Room {i}", defaults={"capacity": 20})[0] for i in (1, 2, 3)]
        subjects = [
            Subject.objects.get_or_create(name=n, level=l)[0]
            for n, l in [("Mathematics", "Grade 9"), ("English", "B1"), ("Physics", "Grade 10")]
        ]
        groups = []
        plan = [
            ("Math G9 – A", 0, 0, [(6, time(16)), (2, time(16))], 600),
            ("English B1 – Evening", 1, 1, [(0, time(18)), (3, time(18))], 500),
            ("Physics G10", 2, 2, [(1, time(17)), (4, time(17))], 650),
        ]
        for name, s, t, slots, price in plan:
            g, _ = Group.objects.get_or_create(
                name=name,
                defaults={"subject": subjects[s], "teacher": teachers[t], "room": rooms[t], "branch": branch,
                          "capacity": 12, "price": price},
            )
            for wd, start in slots:
                WeeklySlot.objects.get_or_create(
                    group=g, weekday=wd, start_time=start,
                    defaults={"end_time": (timezone.datetime.combine(timezone.localdate(), start) + timedelta(minutes=90)).time()},
                )
            groups.append(g)

        names = [
            ("Youssef", "Ali"), ("Malak", "Ali"), ("Hana", "Samir"), ("Karim", "Nabil"), ("Laila", "Mostafa"),
            ("Adam", "Tarek"), ("Nour", "Ibrahim"), ("Ziad", "Hany"), ("Farida", "Ashraf"), ("Omar", "Khaled"),
        ]
        students = []
        for i, (first, last) in enumerate(names, start=1):
            u = user(f"s{i:03d}", first, last, Role.STUDENT)
            sp, _ = StudentProfile.objects.get_or_create(
                user=u, defaults={"student_code": f"ST-{i:04d}", "grade": "Grade 9", "parental_consent": True}
            )
            students.append(sp)
        parent = user("p.ali", "Khaled", "Ali", Role.PARENT, phone="+201000000000")
        pp, _ = ParentProfile.objects.get_or_create(user=parent, defaults={"relation": "Father"})
        pp.children.add(students[0], students[1])  # siblings
        for i, sp in enumerate(students[2:], start=3):
            p = user(f"p{i:03d}", "Parent", sp.user.last_name, Role.PARENT)
            ParentProfile.objects.get_or_create(user=p)[0].children.add(sp)

        for i, sp in enumerate(students):
            enroll(sp, groups[i % 3])
            if i % 2 == 0:
                enroll(sp, groups[(i + 1) % 3])

        today = timezone.localdate()
        for g in groups:
            generate_sessions(g, today - timedelta(days=14), today + timedelta(days=28))
            for session in g.sessions.filter(date__lt=today):
                for j, e in enumerate(g.enrollments.filter(status="active")):
                    record_attendance(session, e.student, "absent" if (j + session.date.day) % 7 == 0 else "present",
                                      recorded_by=g.teacher)
                session.status = "done"
                session.save()

        generate_monthly_invoices(today)
        for inv in students[0].invoices.all()[:1]:
            take_payment(inv, inv.balance, "cash", received_by=admin)

        for g in groups:
            Assignment.objects.get_or_create(
                group=g, title=f"{g.subject.name} – worksheet 1",
                defaults={"teacher": g.teacher, "instructions": "Solve all questions and upload a clear photo.",
                          "due_at": timezone.now() + timedelta(days=3), "max_grade": 10},
            )

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready. Accounts: owner, reception, t.ahmed, s001, p.ali (all use the password you gave)."
        ))
