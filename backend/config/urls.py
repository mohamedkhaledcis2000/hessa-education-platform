from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.academics import views as academics
from apps.accounts import views as accounts
from apps.finance import views as finance
from apps.learning import views as learning
from apps.notifications import views as notifications
from apps.reports import views as reports

router = DefaultRouter()
router.register("branches", accounts.BranchViewSet, basename="branch")
router.register("users", accounts.UserViewSet, basename="user")
router.register("students", accounts.StudentViewSet, basename="student")
router.register("parents", accounts.ParentViewSet, basename="parent")
router.register("teachers", accounts.TeacherViewSet, basename="teacher")
router.register("audit-logs", accounts.AuditLogViewSet, basename="auditlog")
router.register("subjects", academics.SubjectViewSet, basename="subject")
router.register("rooms", academics.RoomViewSet, basename="room")
router.register("groups", academics.GroupViewSet, basename="group")
router.register("slots", academics.WeeklySlotViewSet, basename="slot")
router.register("enrollments", academics.EnrollmentViewSet, basename="enrollment")
router.register("sessions", academics.SessionViewSet, basename="session")
router.register("attendance", academics.AttendanceViewSet, basename="attendance")
router.register("invoices", finance.InvoiceViewSet, basename="invoice")
router.register("payments", finance.PaymentViewSet, basename="payment")
router.register("assignments", learning.AssignmentViewSet, basename="assignment")
router.register("submissions", learning.SubmissionViewSet, basename="submission")
router.register("materials", learning.MaterialViewSet, basename="material")
router.register("notifications", notifications.NotificationViewSet, basename="notification")
router.register("announcements", notifications.AnnouncementViewSet, basename="announcement")

api = [
    path("auth/login/", accounts.LoginView.as_view(), name="login"),
    path("auth/otp/request/", accounts.OTPRequestView.as_view(), name="otp_request"),
    path("auth/otp/verify/", accounts.OTPVerifyView.as_view(), name="otp_verify"),
    path("auth/otp/select/", accounts.OTPSelectView.as_view(), name="otp_select"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/logout/", accounts.LogoutView.as_view(), name="logout"),
    path("auth/me/", accounts.MeView.as_view(), name="me"),
    path("auth/change-password/", accounts.ChangePasswordView.as_view(), name="change_password"),
    path("reports/dashboard/", reports.DashboardView.as_view()),
    path("reports/daily-cash/", reports.DailyCashReport.as_view()),
    path("reports/attendance/", reports.AttendanceByGroupReport.as_view()),
    path("reports/enrollment/", reports.EnrollmentReport.as_view()),
    path("reports/unpaid/", reports.UnpaidFeesReport.as_view()),
    path("reports/teacher-hours/", reports.TeacherHoursReport.as_view()),
    path("", include(router.urls)),
]

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/v1/", include(api)),
    path("health/", lambda r: JsonResponse({"status": "ok"})),
]

if settings.DEBUG:
    from django.conf.urls.static import static

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
