"use client";

import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Select, Textarea, cx, fmtDateTime } from "@/components/ui";

export default function NotificationsPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const { data, loading, reload } = useApi("notifications");
  const groups = useApi(isStaff(user) ? "groups" : null);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ title: "", body: "", audience: "all", group: "" });
  const [err, setErr] = useState(null);

  async function markAll() {
    await api("notifications/read_all", { method: "POST" });
    reload();
  }

  async function send(e) {
    e.preventDefault();
    setErr(null);
    try {
      await api("announcements", { method: "POST", body: { ...form, group: form.group || null } });
      setOpen(false);
      setForm({ title: "", body: "", audience: "all", group: "" });
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div>
      <PageHeader title={t("notifications")}>
        <Button variant="secondary" onClick={markAll}>{t("markAllRead")}</Button>
        {isStaff(user) && <Button onClick={() => setOpen(true)}>+ {t("newAnnouncement")}</Button>}
      </PageHeader>
      <Card>
        {loading ? <Loading /> : (
          <ul className="divide-y divide-line">
            {rows(data).map((n) => (
              <li key={n.id} className={cx("flex gap-3 py-3", !n.read_at && "font-semibold")}>
                <span className={cx("mt-1.5 h-2 w-2 shrink-0 rounded-full", n.read_at ? "bg-line" : "bg-brand-500")} />
                <div className="flex-1">
                  <div>{n.title}</div>
                  <div className="text-sm font-normal text-muted">{n.body}</div>
                </div>
                <div className="text-xs font-normal text-muted">{fmtDateTime(n.created_at)}</div>
              </li>
            ))}
            {!rows(data).length && <li className="py-8 text-center text-sm text-muted">{t("noData")}</li>}
          </ul>
        )}
      </Card>
      <Modal open={open} title={t("newAnnouncement")} onClose={() => setOpen(false)}>
        <form onSubmit={send} className="space-y-3">
          <Field label={t("title")}><Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
          <Field label={t("details")}><Textarea required value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} /></Field>
          <Field label={t("audience")}>
            <Select value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })} options={[
              { value: "all", label: "All / الكل" }, { value: "parents", label: t("parents") }, { value: "students", label: t("students") },
              { value: "teachers", label: t("teachers") }, { value: "group", label: t("group") },
            ]} />
          </Field>
          {form.audience === "group" && (
            <Field label={t("group")}><Select required placeholder="—" value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })} options={rows(groups.data).map((g) => ({ value: g.id, label: g.name }))} /></Field>
          )}
          <ErrorBox error={err} />
          <Button>{t("save")}</Button>
        </form>
      </Modal>
    </div>
  );
}
