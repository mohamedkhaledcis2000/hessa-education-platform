# HESSA – Education Center Platform

One platform to run an education center end to end: enrollment, class
scheduling, attendance, payments, assignments and parent communication.
A **web dashboard** for staff and a **mobile app** for students, parents and
teachers, in **Arabic and English** with right-to-left support.

| Part | Technology | Folder |
| --- | --- | --- |
| Web dashboard | Next.js 16 (React 19), Tailwind CSS | `frontend/` |
| Mobile app | Flutter / Dart (Android and iOS) | `mobile/` |
| Backend API | Python, Django 5.2 LTS, Django REST Framework | `backend/` |
| Database | MySQL 8 | |
| Sign-in | Mobile number + 6-digit WhatsApp code, or email/username + password | |

## What's included (Phase 1 – MVP)

| Module | Features |
| --- | --- |
| Students | Registration, profile, parent contacts, QR student ID card, search and filters |
| Courses and groups | Subjects, levels, groups, capacity limits, automatic waiting list, teacher and room |
| Scheduling | Weekly timetable per group; room and teacher **clash detection**; sessions generated from the timetable; cancellations and make-up sessions |
| Attendance | One-tap teacher attendance, QR check-in at the door (late after 10 minutes), automatic absence/late alerts to parents |
| Payments | Monthly / per-session / per-course pricing, discounts, automatic **sibling offer**, receipts with print, overdue list, cash, card, Fawry, InstaPay, wallets |
| Assignments | Teacher posts a task, students submit a photo/PDF/text, teacher grades with feedback; parents see status (not started, submitted, late, graded, missed) and get alerts |
| Materials | PDFs, notes and recorded-lesson links per group, optionally hidden from students with overdue fees |
| Notifications | In-app inbox plus push, WhatsApp and SMS hooks; announcements to everyone, a role or a group |
| Roles | Owner, admin/reception, teacher, student, parent, each with their own menu and data scope; audit log |
| Reports | Dashboard, daily cash, attendance per group, unpaid fees (with WhatsApp link), enrollment, teacher hours |

## Mobile app

See [mobile/README.md](mobile/README.md). Every push builds and tests the app
on GitHub Actions; the Android APK can be downloaded from the run's
**Artifacts** (`hessa-apk`).

## Run it with Docker

```bash
cp .env.example .env                  # set MYSQL_PASSWORD and MYSQL_ROOT_PASSWORD
cp backend/.env.example backend/.env  # set DJANGO_SECRET_KEY, JWT_SIGNING_KEY, hosts…
docker compose up -d --build
docker compose exec backend python manage.py createsuperuser
```

Open http://localhost:3000. For a local HTTP-only trial, set `DJANGO_DEBUG=true`
in `backend/.env`. In production, keep it `false` and serve over HTTPS.

## Run it for development

**Backend** (Python 3.12+, a MySQL 8 server):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env    # set DJANGO_DEBUG=true and your MySQL credentials
python manage.py migrate
python manage.py seed_demo --password "Choose-A-Demo-Pass1"   # optional demo data
python manage.py runserver
```

**Frontend** (Node 22+):

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Demo accounts created by `seed_demo` (all use the password you chose):
`owner`, `reception`, `t.ahmed` (teacher), `s001` (student), `p.ali` (parent of two siblings).

## Scheduled jobs

`python manage.py run_scheduled_jobs` should run every hour (the Docker
`scheduler` service does this). It sends assignment reminders 24 hours before the
deadline and alerts parents about missed tasks. Add `--daily` for overdue-fee
reminders and `--monthly` to create the month's invoices.

## Messaging providers

WhatsApp, SMS and push are switched on by setting `WHATSAPP_API_TOKEN`,
`WHATSAPP_PHONE_NUMBER_ID`, `SMS_API_KEY` and `FCM_SERVER_KEY`. Without them,
messages are saved to the in-app inbox and only logged, so test data never
messages real parents. The provider calls live in
`backend/apps/notifications/services.py`.

## Tests

```bash
cd backend && python -m pytest    # needs MySQL (or DB_ENGINE=sqlite for a quick run)
cd frontend && npm run lint && npm run build
```

GitHub Actions runs all of this on every push, against a real MySQL server,
together with security scans (see [SECURITY.md](SECURITY.md)).

## Project layout

```
backend/
  config/            settings (all secrets from env), URLs
  apps/accounts/     users, roles, students, parents, teachers, audit log
  apps/academics/    subjects, rooms, groups, enrollments, timetable, sessions, attendance
  apps/finance/      invoices, payments, receipts, sibling discount
  apps/learning/     assignments, submissions, grading, materials
  apps/notifications/ inbox, announcements, WhatsApp/SMS/push
  apps/reports/      dashboard and reports
  apps/common/       permissions, row scoping, upload checks, protected downloads
  tests/
mobile/
  lib/screens/       language, phone sign-in, WhatsApp code, account choice,
                     home, tasks, attendance, fees, schedule, profile
  lib/services/      API client (tokens in secure storage, auto refresh)
frontend/
  app/(app)/         dashboard, students, groups, schedule, attendance, payments,
                     assignments, materials, teachers, parents, reports, notifications, settings
  app/api/           login/logout and the secure proxy to the Django API
  components/, lib/  UI kit, i18n (ar/en), API client
```

## Roadmap

- **Phase 2:** online quizzes and question bank, gradebook and monthly report-card PDF, live classes, parent–center chat, teacher payroll.
- **Phase 3:** owner analytics across branches, CRM and trial sessions, gamification, AI at-risk alerts, public booking website, inventory.
- **Mobile:** push notifications (Firebase), in-app payments, move to Flutter's new `material_ui` package.
