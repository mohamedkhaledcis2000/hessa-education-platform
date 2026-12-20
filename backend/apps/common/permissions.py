from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.models import Role


def has_role(user, *roles):
    return bool(user and user.is_authenticated and user.role in roles)


class IsCenterStaff(BasePermission):
    """Owner or receptionist/admin."""

    def has_permission(self, request, view):
        return has_role(request.user, Role.OWNER, Role.ADMIN)


class IsOwner(BasePermission):
    def has_permission(self, request, view):
        return has_role(request.user, Role.OWNER)


class StaffWriteOthersRead(BasePermission):
    """Any signed-in user may read (querysets are scoped); only staff may write."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return has_role(request.user, Role.OWNER, Role.ADMIN)


class StaffOrTeacherWrite(BasePermission):
    """Staff and teachers may write; students and parents only read."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return has_role(request.user, Role.OWNER, Role.ADMIN, Role.TEACHER)
