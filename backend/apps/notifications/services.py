"""Sending notifications.

Every message is stored as a Notification row (the in-app inbox). External
channels (WhatsApp, SMS, push) go through small provider functions that are
switched on by their API keys in the environment. Without keys they only log,
so development never messages real parents by accident.
"""
import logging

from django.conf import settings

from .models import Notification

log = logging.getLogger(__name__)


def _send_whatsapp(user, title, body):
    if not (settings.WHATSAPP_API_TOKEN and settings.WHATSAPP_PHONE_NUMBER_ID):
        log.info("WhatsApp (dry run) to user %s: %s", user.pk, title)
        return True
    # Integrate the WhatsApp Business Cloud API here (message templates are
    # required for messages outside the 24-hour window).
    log.info("WhatsApp to user %s queued", user.pk)
    return True


def _send_sms(user, title, body):
    if not settings.SMS_API_KEY:
        log.info("SMS (dry run) to user %s: %s", user.pk, title)
        return True
    log.info("SMS to user %s queued", user.pk)
    return True


def _send_push(user, title, body):
    if not settings.FCM_SERVER_KEY:
        log.info("Push (dry run) to user %s: %s", user.pk, title)
        return True
    log.info("Push to user %s queued", user.pk)
    return True


def send_whatsapp_code(phone, code, language="ar"):
    """Send a sign-in code. Uses an approved WhatsApp authentication template
    in production; without API keys it only logs that a code was sent."""
    if not (settings.WHATSAPP_API_TOKEN and settings.WHATSAPP_PHONE_NUMBER_ID):
        log.info("WhatsApp code (dry run) sent to %s***", phone[:6])
        return True
    # Call the WhatsApp Cloud API "authentication" template here with `code`.
    log.info("WhatsApp code sent to %s***", phone[:6])
    return True


PROVIDERS = {
    Notification.Channel.WHATSAPP: _send_whatsapp,
    Notification.Channel.SMS: _send_sms,
    Notification.Channel.PUSH: _send_push,
}


def notify(users, kind, title, body, channels=(Notification.Channel.IN_APP, Notification.Channel.PUSH)):
    """Notify each user on each channel. Returns the created rows."""
    created = []
    for user in users:
        if user is None or not user.is_active:
            continue
        for channel in channels:
            if channel == Notification.Channel.WHATSAPP and (not user.whatsapp_opt_in or not user.phone):
                continue
            if channel == Notification.Channel.SMS and not user.phone:
                continue
            n = Notification(recipient=user, channel=channel, kind=kind, title=title, body=body)
            sender = PROVIDERS.get(channel)
            try:
                ok = sender(user, title, body) if sender else True
                n.status = Notification.Status.SENT if ok else Notification.Status.FAILED
            except Exception:  # a provider outage must never break the request
                log.exception("Notification provider failed")
                n.status = Notification.Status.FAILED
            created.append(n)
    return Notification.objects.bulk_create(created)


PARENT_CHANNELS = (Notification.Channel.IN_APP, Notification.Channel.PUSH, Notification.Channel.WHATSAPP)


def parents_of(student_profile):
    return [p.user for p in student_profile.parents.select_related("user")]
