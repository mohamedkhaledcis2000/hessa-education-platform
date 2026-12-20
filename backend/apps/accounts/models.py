import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.validators import validate_image_upload


class Role(models.TextChoices):
    OWNER = "owner", _("Owner / manager")
    ADMIN = "admin", _("Receptionist / admin")
    TEACHER = "teacher", _("Teacher")
    STUDENT = "student", _("Student")
    PARENT = "parent", _("Parent")


STAFF_ROLES = {Role.OWNER, Role.ADMIN}


class Branch(models.Model):
    name = models.CharField(max_length=120, unique=True)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "branches"

    def __str__(self):
        return self.name


class User(AbstractUser):
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT, db_index=True)
    phone = models.CharField(max_length=30, blank=True, db_index=True)
    whatsapp_opt_in = models.BooleanField(default=True)
    preferred_language = models.CharField(max_length=2, choices=[("ar", "Arabic"), ("en", "English")], default="ar")
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL, related_name="users")

    def save(self, *args, **kwargs):
        # Phones are stored in one format (+20...) so WhatsApp sign-in can find them.
        from .phone import normalize_phone

        self.phone = normalize_phone(self.phone) or self.phone
        super().save(*args, **kwargs)

    @property
    def is_center_staff(self):
        return self.role in STAFF_ROLES

    def __str__(self):
        return self.get_full_name() or self.username


def student_photo_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    # Random file name: never expose or trust the uploaded name.
    return f"students/{uuid.uuid4().hex}.{ext}"


class StudentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_profile")
    student_code = models.CharField(max_length=20, unique=True)
    grade = models.CharField(max_length=40, blank=True, db_index=True)
    school = models.CharField(max_length=120, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    photo = models.ImageField(upload_to=student_photo_path, blank=True, validators=[validate_image_upload])
    # Random token printed in the ID-card QR code; the DB id is never exposed.
    qr_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    parental_consent = models.BooleanField(default=False, help_text="Parent agreed to data processing for a minor.")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["user__first_name", "user__last_name"]

    def __str__(self):
        return f"{self.user} ({self.student_code})"


class ParentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parent_profile")
    children = models.ManyToManyField(StudentProfile, related_name="parents", blank=True)
    relation = models.CharField(max_length=30, blank=True, help_text="Father, mother, guardian...")

    def __str__(self):
        return str(self.user)


class TeacherProfile(models.Model):
    class PayType(models.TextChoices):
        PER_SESSION = "per_session", _("Per session")
        PERCENTAGE = "percentage", _("Percentage of group revenue")

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teacher_profile")
    bio = models.TextField(blank=True)
    specialization = models.CharField(max_length=120, blank=True)
    pay_type = models.CharField(max_length=20, choices=PayType.choices, default=PayType.PER_SESSION)
    pay_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return str(self.user)


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    action = models.CharField(max_length=20)
    model = models.CharField(max_length=60)
    object_id = models.CharField(max_length=40)
    summary = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.actor} {self.action} {self.model}#{self.object_id}"


from .otp import PhoneCode  # noqa: E402,F401  (register the model)
