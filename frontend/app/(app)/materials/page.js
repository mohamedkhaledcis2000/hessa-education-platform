"use client";

import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Select, Table, fmtDate } from "@/components/ui";

export default function MaterialsPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const canAdd = ["owner", "admin", "teacher"].includes(user.role);
  const [group, setGroup] = useState("");
  const groups = useApi("groups");
  const { data, loading, reload } = useApi("materials", { group });
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ group: "", title: "", video_url: "", paid_only: true });
  const [file, setFile] = useState(null);
  const [err, setErr] = useState(null);
  const groupOptions = rows(groups.data).map((g) => ({ value: g.id, label: g.name }));

  async function save(e) {
    e.preventDefault();
    setErr(null);
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => body.append(k, v));
    if (file) body.append("file", file);
    try {
      await api("materials", { method: "POST", body });
      setOpen(false);
      reload();
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div>
      <PageHeader title={t("materials")}>
        <div className="w-56"><Select placeholder={t("groups")} value={group} onChange={(e) => setGroup(e.target.value)} options={groupOptions} /></div>
        {canAdd && <Button onClick={() => setOpen(true)}>+ {t("addMaterial")}</Button>}
      </PageHeader>
      <Card>
        {loading ? <Loading /> : (
          <Table data={rows(data)} columns={[
            { key: "title", label: t("title"), render: (m) => <b>{m.title}</b> },
            { key: "group_name", label: t("group") },
            { key: "created_at", label: t("date"), render: (m) => fmtDate(m.created_at) },
            { key: "open", label: "", render: (m) => (
              <div className="flex gap-3 text-sm font-semibold">
                {m.file && <a className="text-brand-600" href={m.file} target="_blank" rel="noopener noreferrer">📄 {t("file")}</a>}
                {m.video_url && <a className="text-brand-600" href={m.video_url} target="_blank" rel="noopener noreferrer">▶ {t("video")}</a>}
              </div>
            ) },
          ]} />
        )}
      </Card>
      <Modal open={open} title={t("addMaterial")} onClose={() => setOpen(false)}>
        <form onSubmit={save} className="space-y-3">
          <Field label={t("group")}><Select required placeholder="—" value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })} options={groupOptions} /></Field>
          <Field label={t("title")}><Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
          <Field label={t("file")}><input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx,.mp3,.m4a" onChange={(e) => setFile(e.target.files[0])} /></Field>
          <Field label={t("video")}><Input type="url" value={form.video_url} onChange={(e) => setForm({ ...form, video_url: e.target.value })} /></Field>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.paid_only} onChange={(e) => setForm({ ...form, paid_only: e.target.checked })} />
            Paid students only / للطلاب المسددين فقط
          </label>
          <ErrorBox error={err} />
          <Button>{t("save")}</Button>
        </form>
      </Modal>
    </div>
  );
}
