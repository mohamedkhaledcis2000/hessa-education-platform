from apps.accounts.middleware import client_ip, get_current_request


def log_action(action, instance, actor=None, summary=""):
    from apps.accounts.models import AuditLog

    request = get_current_request()
    if actor is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        actor = request.user
    AuditLog.objects.create(
        actor=actor,
        action=action,
        model=instance._meta.label,
        object_id=str(instance.pk),
        summary=(summary or str(instance))[:255],
        ip_address=client_ip(request),
    )


class AuditedViewSetMixin:
    """Writes an audit-log row for every create, update and delete."""

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action("create", instance)

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action("update", instance)

    def perform_destroy(self, instance):
        log_action("delete", instance)
        instance.delete()
