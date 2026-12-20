import re

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts import otp
from apps.accounts.models import ParentProfile, Role, StudentProfile, User
from apps.accounts.phone import normalize_phone


@pytest.fixture(autouse=True)
def clear_throttles():
    cache.clear()


@pytest.fixture
def family(db):
    kid = User.objects.create(username="kid", role=Role.STUDENT, first_name="Youssef")
    sp = StudentProfile.objects.create(user=kid, student_code="S1")
    # The same mobile number has a parent account and a teacher account.
    parent = User.objects.create(username="mona_p", role=Role.PARENT, first_name="Mona", phone="0100 123 4567")
    ParentProfile.objects.create(user=parent).children.add(sp)
    teacher = User.objects.create(username="mona_t", role=Role.TEACHER, first_name="Mona", phone="+20 100 123 4567")
    return parent, teacher


def grab_code(monkeypatch):
    sent = {}
    monkeypatch.setattr("apps.notifications.services.send_whatsapp_code", lambda phone, code, lang="ar": sent.update(code=code))
    return sent


def test_normalize_phone():
    assert normalize_phone("0100 123 4567") == "+201001234567"
    assert normalize_phone("00201001234567") == "+201001234567"
    assert normalize_phone("abc") == ""


def test_full_flow_with_two_accounts(family, monkeypatch):
    parent, teacher = family
    assert parent.phone == teacher.phone == "+201001234567"
    sent = grab_code(monkeypatch)
    c = APIClient()
    r = c.post("/api/v1/auth/otp/request/", {"phone": "01001234567"}, format="json")
    assert r.status_code == 200 and r.data["sent_to"] == "+20 100 *** 4567"
    assert re.fullmatch(r"\d{6}", sent["code"])
    assert otp.PhoneCode.objects.get().code_hash != sent["code"]  # stored hashed only

    r = c.post("/api/v1/auth/otp/verify/", {"phone": "0100 123 4567", "code": sent["code"]}, format="json")
    assert r.status_code == 200
    roles = {a["role"] for a in r.data["accounts"]}
    assert roles == {"parent", "teacher"}
    parent_card = next(a for a in r.data["accounts"] if a["role"] == "parent")
    assert parent_card["detail"] == "Youssef"

    r2 = c.post("/api/v1/auth/otp/select/", {"ticket": r.data["ticket"], "account": teacher.id}, format="json")
    assert r2.status_code == 200 and r2.data["user"]["role"] == "teacher" and r2.data["access"]

    # Code is single use.
    again = c.post("/api/v1/auth/otp/verify/", {"phone": "01001234567", "code": sent["code"]}, format="json")
    assert again.status_code == 400


def test_ticket_cannot_pick_someone_else(family, monkeypatch):
    sent = grab_code(monkeypatch)
    other = User.objects.create(username="other", role=Role.OWNER)
    c = APIClient()
    c.post("/api/v1/auth/otp/request/", {"phone": "01001234567"}, format="json")
    r = c.post("/api/v1/auth/otp/verify/", {"phone": "01001234567", "code": sent["code"]}, format="json")
    bad = c.post("/api/v1/auth/otp/select/", {"ticket": r.data["ticket"], "account": other.id}, format="json")
    assert bad.status_code == 400
    forged = c.post("/api/v1/auth/otp/select/", {"ticket": r.data["ticket"] + "x", "account": family[0].id}, format="json")
    assert forged.status_code == 400


def test_wrong_codes_burn_the_code(family, monkeypatch):
    sent = grab_code(monkeypatch)
    c = APIClient()
    c.post("/api/v1/auth/otp/request/", {"phone": "01001234567"}, format="json")
    wrong = "000000" if sent["code"] != "000000" else "111111"
    for _ in range(otp.MAX_ATTEMPTS):
        cache.clear()  # isolate from the per-IP throttle
        assert c.post("/api/v1/auth/otp/verify/", {"phone": "01001234567", "code": wrong}, format="json").status_code == 400
    cache.clear()
    late = c.post("/api/v1/auth/otp/verify/", {"phone": "01001234567", "code": sent["code"]}, format="json")
    assert late.status_code == 400  # burned after 5 wrong guesses


def test_unknown_number_gets_same_answer(family, monkeypatch):
    sent = grab_code(monkeypatch)
    r = APIClient().post("/api/v1/auth/otp/request/", {"phone": "01229999999"}, format="json")
    assert r.status_code == 200 and "resend_in" in r.data
    assert not sent and not otp.PhoneCode.objects.exists()


def test_resend_is_rate_limited(family, monkeypatch):
    grab_code(monkeypatch)
    c = APIClient()
    c.post("/api/v1/auth/otp/request/", {"phone": "01001234567"}, format="json")
    r = c.post("/api/v1/auth/otp/request/", {"phone": "01001234567"}, format="json")
    assert r.data["resend_in"] > 0
    assert otp.PhoneCode.objects.count() == 1


def test_login_with_email(db):
    u = User(username="sara", email="sara@example.com", role=Role.TEACHER)
    u.set_password("Str0ng-Test-Pass!")
    u.save()
    r = APIClient().post("/api/v1/auth/login/", {"username": "Sara@Example.com", "password": "Str0ng-Test-Pass!"}, format="json")
    assert r.status_code == 200 and "access" in r.data
