"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Input, Loading, PageHeader, Select, StatusBadge, Table, fmtDate, hhmm, money } from "@/components/ui";

export default function GroupDetail() {
  const { id } = useParams();
  const { t } = useLang();
  const { user } = useAuth();
  const staff = isStaff(user);
  const group = useApi(`groups/${id}`);
  const roster = useApi(user.role === "student" || user.role === "parent" ? null : `groups/${id}/roster`);
  const sessions = useApi("sessions", { group: id, date__gte: new Date().toISOString().slice(0, 10) });
  const [slot, setSlot] = useState({ weekday: "6", start_time: "16:00", end_time: "17:30" });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState(null);

  if (group.loading) return <Loading />;
  if (group.error) return <ErrorBox error={group.error} />;
  const g = group.data;
  const weekdays = t("weekdays");

  async function run(fn) {
    setErr(null);
    setMsg("");
    try {
      await fn();
    } catch (e) {
      setErr(e);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title={g.name} subtitle={`${g.subject_name} · ${g.teacher_name || "—"} · ${g.room_name || "—"} · ${money(g.price)}`}>
        {staff && (
          <Button variant="secondary" onClick={() => run(async () => {
            const r = await api(`groups/${id}/generate_sessions`, { method: "POST", body: {} });
            setMsg(`+${r.created}`);
            sessions.reload();
          })}>{t("generateSessions")}</Button>
        )}
      </PageHeader>
      {msg && <div className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">{t("saved")} {msg}</div>}
      <ErrorBox error={err} />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title={t("weeklySlots")}>
          <ul className="space-y-2 text-sm">
            {g.slots.map((s) => (
              <li key={s.id} className="flex items-center justify-between rounded-xl bg-canvas px-3 py-2">
                <span>{weekdays[s.weekday]} · {hhmm(s.start_time)}–{hhmm(s.end_time)}</span>
                {staff && <button className="text-red-600" onClick={() => run(async () => { await api(`slots/${s.id}`, { method: "DELETE" }); group.reload(); })}>×</button>}
              </li>
            ))}
            {!g.slots.length && <li className="text-muted">—</li>}
          </ul>
          {staff && (
            <div className="mt-4 grid grid-cols-3 gap-2">
              <Select value={slot.weekday} onChange={(e) => setSlot({ ...slot, weekday: e.target.value })}
                options={weekdays.map((d, i) => ({ value: String(i), label: d }))} />
              <Input type="time" value={slot.start_time} onChange={(e) => setSlot({ ...slot, start_time: e.target.value })} />
              <Input type="time" value={slot.end_time} onChange={(e) => setSlot({ ...slot, end_time: e.target.value })} />
              <Button className="col-span-3" variant="secondary" onClick={() => run(async () => {
                await api("slots", { method: "POST", body: { ...slot, weekday: Number(slot.weekday), group: g.id } });
                group.reload();
              })}>+ {t("addSlot")}</Button>
            </div>
          )}
        </Card>

        {roster.data && (
          <Card className="lg:col-span-2" title={`${t("roster")} (${g.active_count}/${g.capacity})`}>
            <Table data={roster.data} columns={[
              { key: "student_name", label: t("name"), render: (e) => <Link className="font-semibold text-brand-600" href={`/students/${e.student}`}>{e.student_name}</Link> },
              { key: "status", label: t("status"), render: (e) => <StatusBadge status={e.status} /> },
              { key: "enrolled_at", label: t("date"), render: (e) => fmtDate(e.enrolled_at) },
              ...(staff ? [{ key: "x", label: "", render: (e) => e.status !== "dropped" && (
                <Button size="sm" variant="ghost" onClick={() => run(async () => { await api(`enrollments/${e.id}`, { method: "DELETE" }); roster.reload(); group.reload(); })}>{t("drop")}</Button>
              ) }] : []),
            ]} />
          </Card>
        )}
      </div>

      <Card title={t("upcoming")}>
        <Table data={rows(sessions.data)} columns={[
          { key: "date", label: t("date"), render: (s) => fmtDate(s.date) },
          { key: "time", label: t("time"), render: (s) => `${hhmm(s.start_time)}–${hhmm(s.end_time)}` },
          { key: "room_name", label: t("room") },
          { key: "status", label: t("status"), render: (s) => <StatusBadge status={s.status} /> },
          { key: "a", label: "", render: (s) => user.role !== "student" && user.role !== "parent" &&
            <Link className="text-sm font-semibold text-brand-600" href={`/attendance/${s.id}`}>{t("takeAttendance")}</Link> },
        ]} />
      </Card>
    </div>
  );
}
