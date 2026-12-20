"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import QRCode from "@/components/QRCode";
import {
  Button, Card, ErrorBox, Loading, PageHeader, Select, StatusBadge, Table, fmtDate, money,
} from "@/components/ui";

export default function StudentDetail() {
  const { id } = useParams();
  const { t } = useLang();
  const { user } = useAuth();
  const student = useApi(`students/${id}`);
  const groups = useApi(isStaff(user) ? "groups" : null, { is_active: true });
  const invoices = useApi("invoices", { student: id });
  const attendance = useApi("attendance", { student: id });
  const [groupId, setGroupId] = useState("");
  const [err, setErr] = useState(null);

  if (student.loading) return <Loading />;
  if (student.error) return <ErrorBox error={student.error} />;
  const s = student.data;

  async function enroll() {
    setErr(null);
    try {
      await api("enrollments", { method: "POST", body: { student: s.id, group: Number(groupId) } });
      setGroupId("");
      student.reload();
    } catch (e) {
      setErr(e);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title={s.user.full_name} subtitle={`${s.student_code} · ${s.grade || ""}`}>
        <Button variant="secondary" onClick={() => window.print()}>ID card</Button>
      </PageHeader>
      <div className="grid gap-6 lg:grid-cols-3">
        <Card title={t("details")}>
          <div className="print-area mb-4 flex items-center gap-4 rounded-2xl border border-line p-4">
            <QRCode value={s.qr_token} size={104} />
            <div>
              <div className="font-extrabold">{s.user.full_name}</div>
              <div className="text-sm text-muted">{s.student_code}</div>
              <div className="text-sm text-muted">{s.grade}</div>
            </div>
          </div>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between"><dt className="text-muted">{t("school")}</dt><dd>{s.school || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-muted">{t("phone")}</dt><dd>{s.user.phone || "—"}</dd></div>
            <div className="flex justify-between"><dt className="text-muted">{t("username")}</dt><dd>{s.user.username}</dd></div>
          </dl>
          <h3 className="mb-2 mt-5 font-bold">{t("parents")}</h3>
          {s.parents.length ? s.parents.map((p) => (
            <div key={p.id} className="text-sm">{p.name} · {p.phone || "—"} <span className="text-muted">{p.relation}</span></div>
          )) : <div className="text-sm text-muted">—</div>}
        </Card>

        <Card className="lg:col-span-2" title={t("groups")}>
          <Table data={s.groups} columns={[
            { key: "name", label: t("group") },
            { key: "status", label: t("status"), render: (g) => <StatusBadge status={g.status} /> },
          ]} />
          {isStaff(user) && (
            <div className="mt-4 flex gap-2">
              <Select placeholder={t("enrollIn")} value={groupId} onChange={(e) => setGroupId(e.target.value)}
                options={rows(groups.data).map((g) => ({ value: g.id, label: `${g.name} (${g.capacity - g.active_count} ${t("seatsLeft")})` }))} />
              <Button disabled={!groupId} onClick={enroll}>{t("enroll")}</Button>
            </div>
          )}
          <ErrorBox error={err} />
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title={t("invoices")}>
          <Table data={rows(invoices.data)} columns={[
            { key: "description", label: t("details") },
            { key: "total", label: t("total"), render: (i) => money(i.total) },
            { key: "balance", label: t("balance"), render: (i) => money(i.balance) },
            { key: "status", label: t("status"), render: (i) => <StatusBadge status={i.status} /> },
          ]} />
        </Card>
        <Card title={t("attendance")}>
          <Table data={rows(attendance.data).slice(0, 10)} columns={[
            { key: "date", label: t("date"), render: (a) => fmtDate(a.date) },
            { key: "group_name", label: t("group") },
            { key: "status", label: t("status"), render: (a) => <StatusBadge status={a.status} /> },
          ]} />
        </Card>
      </div>
    </div>
  );
}
