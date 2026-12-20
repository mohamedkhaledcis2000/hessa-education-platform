from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import AuditLog, Branch, ParentProfile, StudentProfile, TeacherProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "first_name", "last_name", "role", "phone", "is_active"]
    list_filter = ["role", "is_active", "branch"]
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Center", {"fields": ("role", "phone", "branch", "preferred_language", "whatsapp_opt_in")}),
    )


@admin.register(StudentProfile)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["student_code", "user", "grade", "parental_consent"]
    search_fields = ["student_code", "user__first_name", "user__last_name"]


admin.site.register(Branch)
admin.site.register(ParentProfile)
admin.site.register(TeacherProfile)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["created_at", "actor", "action", "model", "object_id", "ip_address"]
    list_filter = ["action", "model"]

    def has_change_permission(self, request, obj=None):
        return False  # the audit log is append-only

    def has_delete_permission(self, request, obj=None):
        return False
