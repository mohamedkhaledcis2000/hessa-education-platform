"""Sign-in with a mobile number and a 6-digit code sent on WhatsApp.

Security rules:
- codes are random (secrets), stored only as an HMAC, valid 5 minutes, single use;
- at most 5 wrong guesses per code, then it is burned;
- at most one code per number every 60 seconds and 5 per hour;
- the response to "send code" is the same whether or not the number exists,
  so the endpoint cannot be used to find out who studies at the center;
- after a correct code the client gets a short-lived signed ticket listing the
  accounts linked to that number; it picks one and gets normal JWT tokens.
"""
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.db import models, transaction
from django.utils import timezone

log = logging.getLogger(__name__)

CODE_TTL = timedelta(minutes=5)
RESEND_AFTER = timedelta(seconds=60)
MAX_PER_HOUR = 5
MAX_ATTEMPTS = 5
TICKET_MAX_AGE = 10 * 60  # seconds
TICKET_SALT = "accounts.otp.ticket"


class PhoneCode(models.Model):
    phone = models.CharField(max_length=20, db_index=True)
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        app_label = "accounts"
        ordering = ["-created_at"]


def _hash(phone, code):
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def accounts_for_phone(phone):
    from .models import User

    return list(User.objects.filter(phone=phone, is_active=True).order_by("role", "id"))


def send_code(phone, ip=None):
    """Create and send a code. Returns seconds until a new code may be requested."""
    now = timezone.now()
    recent = PhoneCode.objects.filter(phone=phone, created_at__gte=now - timedelta(hours=1))
    last = recent.first()
    if last and now - last.created_at < RESEND_AFTER:
        return int((RESEND_AFTER - (now - last.created_at)).total_seconds()) + 1
    if recent.count() >= MAX_PER_HOUR:
        return 3600
    users = accounts_for_phone(phone)
    if not users:
        # Same answer as for a real number; nothing is sent or stored.
        log.info("OTP requested for unknown number")
        return int(RESEND_AFTER.total_seconds())
    code = f"{secrets.randbelow(10**6):06d}"
    with transaction.atomic():
        PhoneCode.objects.filter(phone=phone, used=False).update(used=True)
        PhoneCode.objects.create(
            phone=phone, code_hash=_hash(phone, code), expires_at=now + CODE_TTL, ip_address=ip
        )
    from apps.notifications.services import send_whatsapp_code

    send_whatsapp_code(phone, code, users[0].preferred_language)
    if settings.DEBUG:
        log.warning("DEBUG ONLY – sign-in code for %s: %s", phone, code)
    return int(RESEND_AFTER.total_seconds())


def check_code(phone, code):
    """True if the code is right. Wrong guesses are counted; the code is single use."""
    with transaction.atomic():
        entry = (
            PhoneCode.objects.select_for_update()
            .filter(phone=phone, used=False, expires_at__gt=timezone.now())
            .first()
        )
        if entry is None:
            return False
        if entry.attempts >= MAX_ATTEMPTS:
            entry.used = True
            entry.save(update_fields=["used"])
            return False
        if hmac.compare_digest(entry.code_hash, _hash(phone, str(code).strip())):
            entry.used = True
            entry.save(update_fields=["used"])
            return True
        entry.attempts += 1
        if entry.attempts >= MAX_ATTEMPTS:
            entry.used = True
        entry.save(update_fields=["attempts", "used"])
        return False


def make_ticket(phone, users):
    return signing.dumps({"p": phone, "u": [u.id for u in users]}, salt=TICKET_SALT)


def read_ticket(ticket):
    try:
        return signing.loads(ticket, salt=TICKET_SALT, max_age=TICKET_MAX_AGE)
    except signing.BadSignature:
        return None
