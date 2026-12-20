"""Row-level scoping: each role only ever sees its own slice of the data."""
from apps.accounts.models import Role, StudentProfile


def visible_student_ids(user):
    """IDs of StudentProfiles this user may see, or None meaning 'all'."""
    if user.role in (Role.OWNER, Role.ADMIN):
        return None
    if user.role == Role.TEACHER:
        return StudentProfile.objects.filter(
            enrollments__group__teacher=user, enrollments__status="active"
        ).values_list("id", flat=True).distinct()
    if user.role == Role.STUDENT:
        return StudentProfile.objects.filter(user=user).values_list("id", flat=True)
    if user.role == Role.PARENT:
        return StudentProfile.objects.filter(parents__user=user).values_list("id", flat=True)
    return StudentProfile.objects.none().values_list("id", flat=True)


def scope_by_student(qs, user, field="student"):
    ids = visible_student_ids(user)
    if ids is None:
        return qs
    return qs.filter(**{f"{field}__in": list(ids)})


def visible_group_filter(user, prefix=""):
    """Filter kwargs for a Group queryset (prefix e.g. 'group__')."""
    if user.role in (Role.OWNER, Role.ADMIN):
        return {}
    if user.role == Role.TEACHER:
        return {f"{prefix}teacher": user}
    ids = list(visible_student_ids(user))
    return {
        f"{prefix}enrollments__student__in": ids,
        f"{prefix}enrollments__status": "active",
    }
