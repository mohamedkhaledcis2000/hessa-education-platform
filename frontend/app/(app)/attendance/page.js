"use client";

import Link from "next/link";
import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Input, Loading, PageHeader, StatusBadge, Table, Tabs, fmtDate, hhmm } from "@/components/ui";

export default function AttendancePage() {
  const { user } = useAuth();
  return user.role === "parent" ? <ChildAttendance user={user} /> : <SessionsForDay user={user} />;
}

function SessionsForDay({ user }) {
  const { t } = useLang();
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const { data, loading } = useApi("sessions", { date });
  const [qr, setQr] = useState("");
  const [result, setResult] = useState(null);
  const [err, setErr] = useState(null);

  async function checkIn(e) {
    e.preventDefault();
    setErr(null);
    setResult(null);
    try {
      const r = await api("attendance/qr_checkin", { method: "POST", body: { qr_token: qr.trim() } });
      setResult(r);
      setQr("");
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title={t("attendance")}>
        <Input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
      </PageHeader>
      {isStaff(user) && (
        <Card title={t("qrCheckIn")}>
          <form onSubmit={checkIn} className="flex gap-2">
            {/* USB / phone barcode scanners type the code and press Enter. */}
            <Input autoFocus placeholder={t("scanHint")} value={qr} onChange={(e) => setQr(e.target.value)} />
            <Button disabled={!qr}>{t("checkIn")}</Button>
          </form>
          {result && (
            <div className="mt-3 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">
              ✓ {result.student_name} — {result.group_name} — <StatusBadge status={result.status} />
            </div>
          )}
          <div className="mt-3"><ErrorBox error={err} /></div>
        </Card>
      )}
      <Card title={t("todaySessions")}>
        {loading ? <Loading /> : (
          <Table data={rows(data)} columns={[
            { key: "time", label: t("time"), render: (s) => `${hhmm(s.start_time)}–${hhmm(s.end_time)}` },
            { key: "group_name", label: t("group") },
            { key: "teacher_name", label: t("teacher") },
            { key: "room_name", label: t("room") },
            { key: "status", label: t("status"), render: (s) => <StatusBadge status={s.status} /> },
            { key: "a", label: "", render: (s) => s.status !== "cancelled" && (
              <Link href={`/attendance/${s.id}`} className="font-semibold text-brand-600">{t("takeAttendance")}</Link>
            ) },
          ]} />
        )}
      </Card>
    </div>
  );
}

function ChildAttendance({ user }) {
  const { t } = useLang();
  const [child, setChild] = useState(user.children[0]?.id);
  const { data, loading } = useApi(child ? "attendance" : null, { student: child });
  return (
    <div>
      <PageHeader title={t("attendance")} />
      {user.children.length > 1 && <Tabs value={child} onChange={setChild} tabs={user.children.map((c) => ({ value: c.id, label: c.name }))} />}
      <Card>
        {loading ? <Loading /> : (
          <Table data={rows(data)} columns={[
            { key: "date", label: t("date"), render: (a) => fmtDate(a.date) },
            { key: "group_name", label: t("group") },
            { key: "check_in_time", label: t("time"), render: (a) => (a.check_in_time ? new Date(a.check_in_time).toLocaleTimeString("en-GB", { timeStyle: "short" }) : "—") },
            { key: "status", label: t("status"), render: (a) => <StatusBadge status={a.status} /> },
          ]} />
        )}
      </Card>
    </div>
  );
}
