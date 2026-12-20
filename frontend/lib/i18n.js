"use client";

import { createContext, useCallback, useContext, useEffect, useSyncExternalStore } from "react";

const dict = {
  en: {
    appName: "HESSA", tagline: "Run your center from one place",
    signIn: "Sign in", username: "Username", password: "Password", signingIn: "Signing in…",
    invalid_credentials: "Wrong username or password.", too_many_attempts: "Too many attempts. Wait a minute and try again.",
    dashboard: "Dashboard", students: "Students", groups: "Groups & courses", schedule: "Schedule",
    attendance: "Attendance", payments: "Payments", assignments: "Assignments", materials: "Materials",
    notifications: "Notifications", reports: "Reports", teachers: "Teachers", parents: "Parents",
    settings: "Settings", logout: "Sign out", home: "Home", myChildren: "My children",
    search: "Search…", add: "Add", save: "Save", cancel: "Cancel", close: "Close", edit: "Edit", delete: "Delete",
    loading: "Loading…", noData: "Nothing here yet.", actions: "Actions", status: "Status", name: "Name",
    phone: "Phone", email: "Email", grade: "Grade", code: "Code", group: "Group", subject: "Subject",
    teacher: "Teacher", room: "Room", capacity: "Capacity", price: "Price", date: "Date", time: "Time",
    from: "From", to: "To", total: "Total", amount: "Amount", balance: "Balance", due: "Due", method: "Method",
    firstName: "First name", lastName: "Last name", school: "School", notes: "Notes", details: "Details",
    totalStudents: "Students", activeEnrollments: "Active enrollments", sessionsToday: "Sessions today",
    cashToday: "Cash today", revenueMonth: "Revenue this month", overdue: "Overdue fees",
    attendanceRate: "Attendance (30 days)", waitlisted: "On waiting list", revenueTrend: "Revenue, last 6 months",
    todaySessions: "Today's sessions", takeAttendance: "Take attendance", present: "Present", absent: "Absent",
    late: "Late", excused: "Excused", allPresent: "Mark all present", saved: "Saved", qrCheckIn: "QR check-in",
    scanHint: "Scan or paste the code from the student card", checkIn: "Check in",
    addStudent: "Add student", initialPassword: "First password (share it once, it is not shown again)",
    enroll: "Enroll", enrollIn: "Enroll in a group", seatsLeft: "seats left", waitlist: "Waiting list",
    active: "Active", dropped: "Dropped", drop: "Drop", roster: "Students in group", weeklySlots: "Weekly timetable",
    addSlot: "Add time", generateSessions: "Create sessions (4 weeks)", addGroup: "Add group",
    invoices: "Invoices", pay: "Take payment", receipt: "Receipt", paid: "Paid", unpaid: "Unpaid",
    partial: "Partly paid", void: "Void", generateInvoices: "Generate this month's invoices",
    sendReminders: "Send fee reminders", printReceipt: "Print receipt", cash: "Cash", card: "Card",
    newAssignment: "New assignment", title: "Title", instructions: "Instructions", dueAt: "Due",
    maxGrade: "Max grade", attachment: "Attachment", submissions: "Submissions", submit: "Submit",
    yourAnswer: "Your answer", uploadFile: "Upload photo or PDF", gradeIt: "Grade", feedback: "Feedback",
    not_started: "Not started", submitted: "Submitted", graded: "Graded", missed: "Missed",
    toDo: "To do", markAllRead: "Mark all as read", announcement: "Announcement", newAnnouncement: "New announcement",
    audience: "Audience", dailyCash: "Daily cash", attendanceByGroup: "Attendance by group",
    unpaidFees: "Unpaid fees", enrollmentReport: "Enrollment", changePassword: "Change password",
    oldPassword: "Current password", newPassword: "New password", language: "Language",
    upcoming: "Upcoming sessions", myTasks: "My tasks", fees: "Fees", progress: "Progress",
    cancelled: "Cancelled", scheduled: "Scheduled", done: "Done", makeup: "Make-up", cancelSession: "Cancel session",
    reason: "Reason", week: "Week", prev: "Previous", next: "Next", today: "Today", online: "Online link",
    addTeacher: "Add teacher", addParent: "Add parent", children: "Children", specialization: "Specialization",
    relation: "Relation", error: "Something went wrong.", file: "File", video: "Video link", addMaterial: "Add material",
    view: "View", days: "days", owner: "Owner", admin: "Reception", student: "Student", parent: "Parent",
    fawry: "Fawry", instapay: "InstaPay", wallet: "Mobile wallet",
    welcome: "Welcome to HESSA", welcomeSub: "Sign in with the mobile number registered at your center.",
    mobileNumber: "Mobile number", whatsappHint: "We'll send a 6-digit code on WhatsApp", sendCode: "Send code",
    or: "or", signInPassword: "Sign in with email or username", signInPhone: "Sign in with mobile number",
    emailOrUsername: "Email or username", enterCode: "Enter the verification code",
    codeSent: "We sent a 6-digit code on WhatsApp to", changeNumber: "Change number", verify: "Verify",
    resendIn: "Resend code in", resend: "Resend code", invalid_code: "The code is wrong or expired.",
    howContinue: "How would you like to continue?", studentDesc: "Classes, homework, grades",
    weekdays: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
  },
  ar: {
    appName: "حصة", tagline: "أدر مركزك من مكان واحد",
    signIn: "تسجيل الدخول", username: "اسم المستخدم", password: "كلمة المرور", signingIn: "جارٍ الدخول…",
    invalid_credentials: "اسم المستخدم أو كلمة المرور غير صحيحة.", too_many_attempts: "محاولات كثيرة. انتظر دقيقة ثم حاول مرة أخرى.",
    dashboard: "لوحة التحكم", students: "الطلاب", groups: "المجموعات والكورسات", schedule: "الجدول",
    attendance: "الحضور", payments: "المدفوعات", assignments: "الواجبات", materials: "المواد التعليمية",
    notifications: "الإشعارات", reports: "التقارير", teachers: "المدرسون", parents: "أولياء الأمور",
    settings: "الإعدادات", logout: "تسجيل الخروج", home: "الرئيسية", myChildren: "أبنائي",
    search: "بحث…", add: "إضافة", save: "حفظ", cancel: "إلغاء", close: "إغلاق", edit: "تعديل", delete: "حذف",
    loading: "جارٍ التحميل…", noData: "لا توجد بيانات بعد.", actions: "إجراءات", status: "الحالة", name: "الاسم",
    phone: "الهاتف", email: "البريد", grade: "الصف", code: "الكود", group: "المجموعة", subject: "المادة",
    teacher: "المدرس", room: "القاعة", capacity: "السعة", price: "السعر", date: "التاريخ", time: "الوقت",
    from: "من", to: "إلى", total: "الإجمالي", amount: "المبلغ", balance: "المتبقي", due: "الاستحقاق", method: "طريقة الدفع",
    firstName: "الاسم الأول", lastName: "اسم العائلة", school: "المدرسة", notes: "ملاحظات", details: "التفاصيل",
    totalStudents: "الطلاب", activeEnrollments: "الاشتراكات النشطة", sessionsToday: "حصص اليوم",
    cashToday: "خزينة اليوم", revenueMonth: "إيراد الشهر", overdue: "رسوم متأخرة",
    attendanceRate: "نسبة الحضور (30 يوم)", waitlisted: "على قائمة الانتظار", revenueTrend: "الإيراد آخر 6 شهور",
    todaySessions: "حصص اليوم", takeAttendance: "تسجيل الحضور", present: "حاضر", absent: "غائب",
    late: "متأخر", excused: "بعذر", allPresent: "الكل حاضر", saved: "تم الحفظ", qrCheckIn: "تسجيل بالـ QR",
    scanHint: "امسح أو الصق الكود من كارنيه الطالب", checkIn: "تسجيل",
    addStudent: "إضافة طالب", initialPassword: "كلمة المرور الأولى (تظهر مرة واحدة فقط)",
    enroll: "تسجيل", enrollIn: "تسجيل في مجموعة", seatsLeft: "مقاعد متاحة", waitlist: "قائمة الانتظار",
    active: "نشط", dropped: "منسحب", drop: "سحب", roster: "طلاب المجموعة", weeklySlots: "المواعيد الأسبوعية",
    addSlot: "إضافة موعد", generateSessions: "إنشاء الحصص (4 أسابيع)", addGroup: "إضافة مجموعة",
    invoices: "الفواتير", pay: "تحصيل", receipt: "إيصال", paid: "مدفوع", unpaid: "غير مدفوع",
    partial: "مدفوع جزئيًا", void: "ملغاة", generateInvoices: "إنشاء فواتير الشهر",
    sendReminders: "إرسال تذكير بالرسوم", printReceipt: "طباعة الإيصال", cash: "نقدي", card: "بطاقة",
    newAssignment: "واجب جديد", title: "العنوان", instructions: "التعليمات", dueAt: "آخر موعد",
    maxGrade: "الدرجة العظمى", attachment: "مرفق", submissions: "التسليمات", submit: "تسليم",
    yourAnswer: "إجابتك", uploadFile: "ارفع صورة أو PDF", gradeIt: "تصحيح", feedback: "ملاحظات المدرس",
    not_started: "لم يبدأ", submitted: "تم التسليم", graded: "تم التصحيح", missed: "فائت",
    toDo: "مطلوب", markAllRead: "تحديد الكل كمقروء", announcement: "إعلان", newAnnouncement: "إعلان جديد",
    audience: "الجمهور", dailyCash: "خزينة اليوم", attendanceByGroup: "الحضور حسب المجموعة",
    unpaidFees: "رسوم غير مدفوعة", enrollmentReport: "الاشتراكات", changePassword: "تغيير كلمة المرور",
    oldPassword: "كلمة المرور الحالية", newPassword: "كلمة المرور الجديدة", language: "اللغة",
    upcoming: "الحصص القادمة", myTasks: "مهامي", fees: "الرسوم", progress: "التقدم",
    cancelled: "ملغاة", scheduled: "مجدولة", done: "تمت", makeup: "تعويضية", cancelSession: "إلغاء الحصة",
    reason: "السبب", week: "الأسبوع", prev: "السابق", next: "التالي", today: "اليوم", online: "رابط أونلاين",
    addTeacher: "إضافة مدرس", addParent: "إضافة ولي أمر", children: "الأبناء", specialization: "التخصص",
    relation: "صلة القرابة", error: "حدث خطأ.", file: "ملف", video: "رابط الفيديو", addMaterial: "إضافة مادة",
    view: "عرض", days: "يوم", owner: "المالك", admin: "الاستقبال", student: "طالب", parent: "ولي أمر",
    fawry: "فوري", instapay: "إنستاباي", wallet: "محفظة إلكترونية",
    welcome: "أهلاً بك في حصة", welcomeSub: "سجّل الدخول برقم الموبايل المسجل في المركز.",
    mobileNumber: "رقم الموبايل", whatsappHint: "سنرسل لك كود من 6 أرقام على واتساب", sendCode: "إرسال الكود",
    or: "أو", signInPassword: "الدخول بالبريد الإلكتروني أو اسم المستخدم", signInPhone: "الدخول برقم الموبايل",
    emailOrUsername: "البريد الإلكتروني أو اسم المستخدم", enterCode: "أدخل كود التحقق",
    codeSent: "أرسلنا كود من 6 أرقام على واتساب إلى", changeNumber: "تغيير الرقم", verify: "تحقق",
    resendIn: "إعادة الإرسال بعد", resend: "إعادة إرسال الكود", invalid_code: "الكود غير صحيح أو انتهت صلاحيته.",
    howContinue: "كيف تريد المتابعة؟", studentDesc: "الحصص، الواجبات، الدرجات",
    weekdays: ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"],
  },
};

const LangContext = createContext({ lang: "ar", t: (k) => k, setLang: () => {} });

const listeners = new Set();
function readLang() {
  try {
    const saved = window.localStorage.getItem("lang");
    return saved === "en" ? "en" : "ar";
  } catch {
    return "ar";
  }
}
function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function LangProvider({ children }) {
  // The server always renders Arabic; the browser then switches to the saved choice.
  const lang = useSyncExternalStore(subscribe, readLang, () => "ar");

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  }, [lang]);

  const setLang = useCallback((l) => {
    try {
      window.localStorage.setItem("lang", l);
    } catch {}
    listeners.forEach((fn) => fn());
  }, []);

  const t = useCallback((key) => dict[lang][key] ?? dict.en[key] ?? key, [lang]);
  return <LangContext.Provider value={{ lang, t, setLang }}>{children}</LangContext.Provider>;
}

export const useLang = () => useContext(LangContext);
