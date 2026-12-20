"use client";

import Link from "next/link";
import { useState } from "react";
import { rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Card, ErrorBox, Loading, Stat, StatusBadge, Table, Tabs, fmtDate, fmtDateTime, hhmm, money } from "@/components/ui";

export default function DashboardPage() {
  const { user } = useAuth();
  if (isStaff(user)) return <StaffDashboard />;
  if (user.role === "teacher") return <TeacherHome />;
  return <FamilyHome user={user} />;
}

function RevenueChart({ data }) {
  const max = Math.max(1, ...data.map((d) => Number(d.total)));
  return (
    <div className="flex h-48 items-end gap-3">
      {data.map((d) => (
        <div key={d.month} className="flex flex-1 flex-col items-center gap-2">
          <div className="text-xs font-semibold text-muted">{Number(d.total).toLocaleString("en-US")}</div>
          <div className="w-full rounded-t-lg bg-brand-500" style={{ height: `${(Number(d.total) / max) * 140 + 4}px` }} />
          <div className="text-xs text-muted">{d.month.slice(5)}/{d.month.slice(2, 4)}</div>
        </div>
      ))}
    </div>
  );
}

function TodaySessions() {
  const { t } = useLang();
  const { data, loading } = useApi("sessions/today");
  if (loading) return <Loading />;
  return (
    <Table data={data} columns={[
      { key: "time", label: t("time"), render: (s) => `${hhmm(s.start_time)}–${hhmm(s.end_time)}` },
      { key: "group_name", label: t("group") },
      { key: "teacher_name", label: t("teacher") },
      { key: "room_name", label: t("room") },
      { key: "status", label: t("status"), render: (s) => <StatusBadge status={s.status} /> },
      { key: "a", label: "", render: (s) => <Link className="font-semibold text-brand-600" href={`/attendance/${s.id}`}>{t("takeAttendance")}</Link> },
    ]} />
  );
}

function StaffDashboard() {
  const { t } = useLang();
  const { data, loading, error } = useApi("reports/dashboard");
  if (loading) return <Loading />;
  if (error) return <ErrorBox error={error} />;
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold">{t("dashboard")}</h1>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label={t("totalStudents")} value={data.students} hint={`${data.active_enrollments} ${t("activeEnrollments")}`} />
        <Stat label={t("cashToday")} value={money(data.cash_today)} tone="green" />
        <Stat label={t("overdue")} value={money(data.overdue_amount)} hint={`${data.overdue_count} ${t("invoices")}`} tone="red" />
        <Stat label={t("attendanceRate")} value={data.attendance_rate_30d != null ? `${data.attendance_rate_30d}%` : "—"} tone="amber" />
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2" title={t("revenueTrend")}><RevenueChart data={data.revenue_trend} /></Card>
        <Card title={t("revenueMonth")}>
          <div className="text-3xl font-extrabold">{money(data.revenue_month)}</div>
          <div className="mt-6 space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-muted">{t("groups")}</span><b>{data.groups}</b></div>
            <div className="flex justify-between"><span className="text-muted">{t("sessionsToday")}</span><b>{data.sessions_today}</b></div>
            <div className="flex justify-between"><span className="text-muted">{t("waitlisted")}</span><b>{data.waitlisted}</b></div>
          </div>
        </Card>
      </div>
      <Card title={t("todaySessions")}><TodaySessions /></Card>
    </div>
  );
}

function TeacherHome() {
  const { t } = useLang();
  const tasks = useApi("assignments", { ordering: "-due_at" });
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold">{t("dashboard")}</h1>
      <Card title={t("todaySessions")}><TodaySessions /></Card>
      <Card title={t("assignments")} action={<Link href="/assignments" className="text-sm font-semibold text-brand-600">{t("view")}</Link>}>
        <Table data={rows(tasks.data).slice(0, 5)} columns={[
          { key: "title", label: t("title") },
          { key: "group_name", label: t("group") },
          { key: "due_at", label: t("dueAt"), render: (a) => fmtDateTime(a.due_at) },
          { key: "submitted_count", label: t("submissions") },
        ]} />
      </Card>
    </div>
  );
}

function FamilyHome({ user }) {
  const { t } = useLang();
  const kids = user.role === "parent" ? user.children : [{ id: user.student_id, name: user.full_name }];
  const [child, setChild] = useState(kids[0]?.id);
  const today = new Date().toISOString().slice(0, 10);
  const sessions = useApi("sessions", { date__gte: today, ordering: "date" });
  const tasks = useApi("assignments");
  const invoices = useApi("invoices", { student: child });
  const attendance = useApi("attendance", { student: child });

  const myTasks = rows(tasks.data).map((a) => ({ ...a, mine: a.my_status?.[String(child)] }));
  const att = rows(attendance.data);
  const presentCount = att.filter((a) => a.status === "present" || a.status === "late").length;
  const open = rows(invoices.data).filter((i) => i.status === "unpaid" || i.status === "partial");

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold">{t("home")}</h1>
      {kids.length > 1 && (
        <Tabs value={child} onChange={setChild} tabs={kids.map((k) => ({ value: k.id, label: k.name }))} />
      )}
      {!kids.length && <Card>{t("noData")}</Card>}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label={t("myTasks")} value={myTasks.filter((a) => a.mine?.status === "not_started").length} hint={t("toDo")} />
        <Stat label={t("missed")} value={myTasks.filter((a) => a.mine?.status === "missed").length} tone="red" />
        <Stat label={t("attendance")} value={att.length ? `${Math.round((100 * presentCount) / att.length)}%` : "—"} tone="green" />
        <Stat label={t("fees")} value={money(open.reduce((s, i) => s + Number(i.balance), 0))} tone="amber" />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title={t("myTasks")}>
          <Table data={myTasks.slice(0, 6)} columns={[
            { key: "title", label: t("title"), render: (a) => <Link className="font-semibold text-brand-600" href={`/assignments/${a.id}`}>{a.title}</Link> },
            { key: "subject_name", label: t("subject") },
            { key: "due_at", label: t("dueAt"), render: (a) => fmtDateTime(a.due_at) },
            { key: "s", label: t("status"), render: (a) => <StatusBadge status={a.mine?.status} /> },
          ]} />
        </Card>
        <Card title={t("upcoming")}>
          <Table data={rows(sessions.data).slice(0, 6)} columns={[
            { key: "date", label: t("date"), render: (s) => fmtDate(s.date) },
            { key: "time", label: t("time"), render: (s) => hhmm(s.start_time) },
            { key: "group_name", label: t("group") },
            { key: "room_name", label: t("room"), render: (s) => s.room_name || (s.online_link ? <a className="text-brand-600" href={s.online_link} target="_blank" rel="noopener noreferrer">{t("online")}</a> : "—") },
            { key: "status", label: t("status"), render: (s) => <StatusBadge status={s.status} /> },
          ]} />
        </Card>
      </div>
    </div>
  );
}
