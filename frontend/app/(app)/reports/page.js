"use client";

import { useState } from "react";
import { useApi } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { Card, Input, Loading, PageHeader, Stat, Table, Tabs, fmtDate, money } from "@/components/ui";

export default function ReportsPage() {
  const { t } = useLang();
  const [tab, setTab] = useState("cash");
  return (
    <div>
      <PageHeader title={t("reports")} />
      <Tabs value={tab} onChange={setTab} tabs={[
        { value: "cash", label: t("dailyCash") },
        { value: "attendance", label: t("attendanceByGroup") },
        { value: "unpaid", label: t("unpaidFees") },
        { value: "enrollment", label: t("enrollmentReport") },
      ]} />
      {tab === "cash" && <DailyCash />}
      {tab === "attendance" && <AttendanceReport />}
      {tab === "unpaid" && <Unpaid />}
      {tab === "enrollment" && <Enrollment />}
    </div>
  );
}

function DailyCash() {
  const { t } = useLang();
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const { data, loading } = useApi("reports/daily-cash", { date });
  return (
    <div className="space-y-4">
      <div className="w-48"><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></div>
      {loading || !data ? <Loading /> : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Stat label={t("total")} value={money(data.total)} tone="green" />
            {data.by_method.map((m) => <Stat key={m.method} label={t(m.method)} value={money(m.total)} hint={`${m.count}`} />)}
          </div>
          <Card>
            <Table data={data.payments} columns={[
              { key: "time", label: t("time") },
              { key: "receipt_number", label: t("receipt") },
              { key: "student", label: t("name") },
              { key: "description", label: t("details") },
              { key: "method", label: t("method"), render: (p) => t(p.method) },
              { key: "amount", label: t("amount"), render: (p) => money(p.amount) },
              { key: "received_by", label: "" },
            ]} />
          </Card>
        </>
      )}
    </div>
  );
}

function AttendanceReport() {
  const { t } = useLang();
  const { data, loading } = useApi("reports/attendance");
  return loading ? <Loading /> : (
    <Card>
      <Table data={data} columns={[
        { key: "group_name", label: t("group") },
        { key: "total", label: t("total") },
        { key: "present", label: t("present") },
        { key: "absent", label: t("absent") },
        { key: "rate", label: "%", render: (r) => (
          <div className="flex items-center gap-2">
            <div className="h-2 w-24 rounded bg-line"><div className="h-2 rounded bg-emerald-500" style={{ width: `${r.rate || 0}%` }} /></div>
            {r.rate}%
          </div>
        ) },
      ]} />
    </Card>
  );
}

function Unpaid() {
  const { t } = useLang();
  const { data, loading } = useApi("reports/unpaid");
  return loading ? <Loading /> : (
    <Card>
      <Table data={data} columns={[
        { key: "student", label: t("name"), render: (r) => <div><b>{r.student}</b><div className="text-xs text-muted">{r.student_code}</div></div> },
        { key: "parent_phone", label: t("phone"), render: (r) => r.parent_phone ? <a className="text-brand-600" href={`https://wa.me/${r.parent_phone.replace(/\D/g, "")}`} target="_blank" rel="noopener noreferrer">{r.parent_phone}</a> : "—" },
        { key: "description", label: t("details") },
        { key: "balance", label: t("balance"), render: (r) => money(r.balance) },
        { key: "due_date", label: t("due"), render: (r) => fmtDate(r.due_date) },
        { key: "days_overdue", label: t("overdue"), render: (r) => (r.days_overdue ? `${r.days_overdue} ${t("days")}` : "—") },
      ]} />
    </Card>
  );
}

function Enrollment() {
  const { t } = useLang();
  const { data, loading } = useApi("reports/enrollment");
  return loading ? <Loading /> : (
    <Card>
      <Table data={data} columns={[
        { key: "name", label: t("group") },
        { key: "subject__name", label: t("subject") },
        { key: "active", label: t("active") },
        { key: "capacity", label: t("capacity") },
        { key: "waitlisted", label: t("waitlist") },
      ]} />
    </Card>
  );
}
