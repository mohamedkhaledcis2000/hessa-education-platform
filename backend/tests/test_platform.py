from datetime import time, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.academics.models import Enrollment, Group, Room, ScheduledSession, Subject
from apps.academics.services import enroll
from apps.accounts.models import ParentProfile, Role, StudentProfile, User
from apps.finance.models import Invoice
from apps.finance.services import generate_monthly_invoices
from apps.learning.models import Assignment
from apps.notifications.models import Notification

PASSWORD = "Str0ng-Test-Pass!"


def make_user(username, role, **extra):
    u = User(username=username, role=role, first_name=username.title(), **extra)
    u.set_password(PASSWORD)
    u.save()
    return u


def client_for(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture(autouse=True)
def clear_throttles():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def world(db):
    owner = make_user("owner", Role.OWNER)
    admin = make_user("admin", Role.ADMIN)
    teacher = make_user("teacher", Role.TEACHER)
    other_teacher = make_user("teacher2", Role.TEACHER)
    room = Room.objects.create(name="R1", capacity=10)
    subject = Subject.objects.create(name="Math", level="G9")
    group = Group.objects.create(name="Math A", subject=subject, teacher=teacher, room=room, capacity=2, price=500)
    other_group = Group.objects.create(name="Math B", subject=subject, teacher=other_teacher, capacity=10, price=400)
    students = []
    for i in range(3):
        u = make_user(f"student{i}", Role.STUDENT)
        students.append(StudentProfile.objects.create(user=u, student_code=f"S{i}"))
    parent = make_user("parent", Role.PARENT, phone="+20100")
    pp = ParentProfile.objects.create(user=parent)
    pp.children.add(students[0], students[1])
    return locals()


def test_login_and_me(world):
    c = APIClient()
    r = c.post("/api/v1/auth/login/", {"username": "owner", "password": PASSWORD}, format="json")
    assert r.status_code == 200 and "access" in r.data and "refresh" in r.data
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    me = c.get("/api/v1/auth/me/")
    assert me.data["role"] == "owner"
    out = c.post("/api/v1/auth/logout/", {"refresh": r.data["refresh"]}, format="json")
    assert out.status_code == 205
    again = c.post("/api/v1/auth/refresh/", {"refresh": r.data["refresh"]}, format="json")
    assert again.status_code == 401  # blacklisted


def test_anonymous_is_rejected(world):
    assert APIClient().get("/api/v1/students/").status_code == 401


def test_capacity_and_waitlist(world):
    g = world["group"]
    s = world["students"]
    assert enroll(s[0], g).status == Enrollment.Status.ACTIVE
    assert enroll(s[1], g).status == Enrollment.Status.ACTIVE
    third = enroll(s[2], g)
    assert third.status == Enrollment.Status.WAITLISTED
    r = client_for(world["admin"]).delete(f"/api/v1/enrollments/{Enrollment.objects.get(student=s[0], group=g).id}/")
    assert r.data["promoted"] == third.id
    third.refresh_from_db()
    assert third.status == Enrollment.Status.ACTIVE


def test_parent_sees_only_own_children(world):
    for s in world["students"]:
        enroll(s, world["other_group"])
    r = client_for(world["parent"]).get("/api/v1/students/")
    codes = {row["student_code"] for row in r.data["results"]}
    assert codes == {"S0", "S1"}


def test_student_cannot_write(world):
    r = client_for(world["students"][0].user).post("/api/v1/subjects/", {"name": "X"}, format="json")
    assert r.status_code == 403


def test_teacher_sees_only_own_groups(world):
    r = client_for(world["teacher"]).get("/api/v1/groups/")
    assert [g["name"] for g in r.data["results"]] == ["Math A"]


def test_room_clash_is_rejected(world):
    c = client_for(world["admin"])
    day = timezone.localdate() + timedelta(days=1)
    body = {"group": world["group"].id, "date": str(day), "start_time": "16:00", "end_time": "17:30", "room": world["room"].id}
    assert c.post("/api/v1/sessions/", body, format="json").status_code == 201
    clash = {**body, "group": world["other_group"].id, "start_time": "17:00", "end_time": "18:00"}
    r = c.post("/api/v1/sessions/", clash, format="json")
    assert r.status_code == 400 and "Clashes" in str(r.data)


def test_absence_alerts_parent(world):
    g, s = world["group"], world["students"][0]
    enroll(s, g)
    session = ScheduledSession.objects.create(group=g, date=timezone.localdate(), start_time=time(16), end_time=time(17))
    r = client_for(world["teacher"]).post(
        f"/api/v1/sessions/{session.id}/attendance/", {"records": [{"student": s.id, "status": "absent"}]}, format="json"
    )
    assert r.status_code == 200
    assert Notification.objects.filter(recipient=world["parent"], kind="absence").exists()


def test_other_teacher_cannot_take_attendance(world):
    session = ScheduledSession.objects.create(group=world["group"], date=timezone.localdate(), start_time=time(9), end_time=time(10))
    r = client_for(world["other_teacher"]).post(f"/api/v1/sessions/{session.id}/attendance/", {"records": []}, format="json")
    assert r.status_code in (403, 404)


def test_invoices_sibling_discount_and_payment(world):
    g = world["other_group"]
    for s in world["students"][:2]:
        enroll(s, g)
    assert generate_monthly_invoices(timezone.localdate()) == 2
    assert generate_monthly_invoices(timezone.localdate()) == 0  # idempotent
    inv = Invoice.objects.filter(student=world["students"][0]).first()
    assert inv.discount == Decimal("40.00")  # 10% sibling offer on 400
    c = client_for(world["admin"])
    too_much = c.post(f"/api/v1/invoices/{inv.id}/pay/", {"amount": "999", "method": "cash"}, format="json")
    assert too_much.status_code == 400
    ok = c.post(f"/api/v1/invoices/{inv.id}/pay/", {"amount": "360", "method": "cash"}, format="json")
    assert ok.status_code == 201 and ok.data["receipt_number"].startswith("R")
    inv.refresh_from_db()
    assert inv.status == Invoice.Status.PAID
    dash = c.get("/api/v1/reports/dashboard/").data
    assert Decimal(dash["cash_today"]) == Decimal("360") and Decimal(dash["revenue_month"]) == Decimal("360")
    months = [m["month"] for m in dash["revenue_trend"]]
    assert len(set(months)) == 6 and months == sorted(months)
    y, mo = map(int, months[0].split("-"))
    assert (int(months[-1][:4]) * 12 + int(months[-1][5:])) - (y * 12 + mo) == 5  # six consecutive months
    cash = c.get("/api/v1/reports/daily-cash/").data
    assert len(cash["payments"]) == 1


def test_teacher_cannot_see_finances(world):
    enroll(world["students"][0], world["group"])
    generate_monthly_invoices(timezone.localdate())
    assert client_for(world["teacher"]).get("/api/v1/invoices/").data["count"] == 0


def test_assignment_flow(world):
    g, s = world["group"], world["students"][0]
    enroll(s, g)
    teacher = client_for(world["teacher"])
    r = teacher.post("/api/v1/assignments/", {
        "group": g.id, "title": "Worksheet", "due_at": (timezone.now() + timedelta(days=1)).isoformat(), "max_grade": 10,
    }, format="json")
    assert r.status_code == 201
    aid = r.data["id"]
    assert Notification.objects.filter(recipient=s.user, kind="assignment_new").exists()

    student = client_for(s.user)
    sub = student.post(f"/api/v1/assignments/{aid}/submit/", {"text_answer": "x = 4"}, format="json")
    assert sub.status_code == 201 and sub.data["status"] == "submitted"

    parent_view = client_for(world["parent"]).get(f"/api/v1/assignments/{aid}/")
    assert parent_view.data["my_status"][str(s.id)]["status"] == "submitted"

    graded = teacher.post(f"/api/v1/submissions/{sub.data['id']}/grade/", {"grade": "9", "feedback": "Good"}, format="json")
    assert graded.status_code == 200 and graded.data["status"] == "graded"
    assert teacher.post(f"/api/v1/submissions/{sub.data['id']}/grade/", {"grade": "11"}, format="json").status_code == 400
    assert Notification.objects.filter(recipient=world["parent"], kind="assignment_graded").exists()


def test_missed_assignment_alerts_parent(world):
    from apps.learning.services import run_assignment_reminders

    enroll(world["students"][0], world["group"])
    Assignment.objects.create(group=world["group"], title="Old", due_at=timezone.now() - timedelta(hours=1))
    _, alerted = run_assignment_reminders()
    assert alerted == 1
    assert Notification.objects.filter(recipient=world["parent"], kind="assignment_late").exists()


def test_upload_rejects_fake_pdf(world):
    from django.core.files.uploadedfile import SimpleUploadedFile

    enroll(world["students"][0], world["group"])
    a = Assignment.objects.create(group=world["group"], title="T", due_at=timezone.now() + timedelta(days=1))
    fake = SimpleUploadedFile("answer.pdf", b"<script>alert(1)</script>", content_type="application/pdf")
    r = client_for(world["students"][0].user).post(f"/api/v1/assignments/{a.id}/submit/", {"file": fake}, format="multipart")
    assert r.status_code == 400


def test_reports_owner_only(world):
    assert client_for(world["admin"]).get("/api/v1/reports/dashboard/").status_code == 200
    assert client_for(world["teacher"]).get("/api/v1/reports/dashboard/").status_code == 403
    assert client_for(world["admin"]).get("/api/v1/audit-logs/").status_code == 403
    assert client_for(world["owner"]).get("/api/v1/audit-logs/").status_code == 200


def test_create_student_returns_one_time_password(world):
    r = client_for(world["admin"]).post("/api/v1/students/", {
        "user": {"username": "newkid", "first_name": "New", "last_name": "Kid"},
        "student_code": "S99", "grade": "G9",
    }, format="json")
    assert r.status_code == 201 and len(r.data["initial_password"]) >= 10
    u = User.objects.get(username="newkid")
    assert u.role == Role.STUDENT and u.check_password(r.data["initial_password"])


def test_files_only_through_scoped_download(world, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    settings.MEDIA_ROOT = tmp_path
    s0, s2 = world["students"][0], world["students"][2]
    enroll(s0, world["group"])
    a = Assignment.objects.create(group=world["group"], title="T", due_at=timezone.now() + timedelta(days=1))
    pdf = SimpleUploadedFile("answer.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    r = client_for(s0.user).post(f"/api/v1/assignments/{a.id}/submit/", {"file": pdf}, format="multipart")
    assert r.status_code == 201
    assert r.data["file"] == f"/api/backend/submissions/{r.data['id']}/download/file"
    url = f"/api/v1/submissions/{r.data['id']}/download/file/"
    assert client_for(s0.user).get(url).status_code == 200
    assert client_for(world["parent"]).get(url).status_code == 200
    assert client_for(s2.user).get(url).status_code == 404  # other student: not in their scope
    assert client_for(world["other_teacher"]).get(url).status_code == 404
