"use client";

import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Table } from "@/components/ui";

export default function ParentsPage() {
  const { t } = useLang();
  const [search, setSearch] = useState("");
  const { data, loading, reload } = useApi("parents", { search });
  const students = useApi("students", { page_size: 200 });
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ first_name: "", last_name: "", username: "", phone: "", relation: "", children: [] });
  const [created, setCreated] = useState(null);
  const [err, setErr] = useState(null);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const studentName = Object.fromEntries(rows(students.data).map((s) => [s.id, s.user.full_name]));

  async function save(e) {
    e.preventDefault();
    setErr(null);
    const { first_name, last_name, username, phone, ...rest } = form;
    try {
      setCreated(await api("parents", { method: "POST", body: { ...rest, user: { first_name, last_name, username, phone } } }));
      reload();
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div>
      <PageHeader title={t("parents")}>
        <Button onClick={() => { setCreated(null); setOpen(true); }}>+ {t("addParent")}</Button>
      </PageHeader>
      <Card>
        <div className="mb-4 max-w-sm"><Input placeholder={t("search")} value={search} onChange={(e) => setSearch(e.target.value)} /></div>
        {loading ? <Loading /> : (
          <Table data={rows(data)} columns={[
            { key: "name", label: t("name"), render: (p) => <b>{p.user.full_name}</b> },
            { key: "phone", label: t("phone"), render: (p) => p.user.phone || "—" },
            { key: "relation", label: t("relation") },
            { key: "children", label: t("children"), render: (p) => p.children.map((c) => studentName[c] || `#${c}`).join("، ") || "—" },
          ]} />
        )}
      </Card>
      <Modal open={open} title={t("addParent")} onClose={() => setOpen(false)}>
        {created ? (
          <div className="space-y-3">
            <p>{created.user.full_name} – {t("username")}: <b>{created.user.username}</b></p>
            <p className="text-sm text-muted">{t("initialPassword")}</p>
            <code className="block rounded-xl bg-canvas p-3 text-lg font-bold">{created.initial_password}</code>
          </div>
        ) : (
          <form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
            <Field label={t("firstName")}><Input required value={form.first_name} onChange={set("first_name")} /></Field>
            <Field label={t("lastName")}><Input value={form.last_name} onChange={set("last_name")} /></Field>
            <Field label={t("username")}><Input required value={form.username} onChange={set("username")} /></Field>
            <Field label={t("phone")} hint="WhatsApp, e.g. +2010..."><Input value={form.phone} onChange={set("phone")} /></Field>
            <Field label={t("relation")}><Input value={form.relation} onChange={set("relation")} /></Field>
            <div className="sm:col-span-2">
              <Field label={t("children")}>
                <select multiple className="h-32 w-full rounded-xl border border-line p-2 text-sm" value={form.children.map(String)}
                  onChange={(e) => setForm({ ...form, children: [...e.target.selectedOptions].map((o) => Number(o.value)) })}>
                  {rows(students.data).map((s) => <option key={s.id} value={s.id}>{s.user.full_name} ({s.student_code})</option>)}
                </select>
              </Field>
            </div>
            <div className="sm:col-span-2"><ErrorBox error={err} /></div>
            <Button className="sm:col-span-2">{t("save")}</Button>
          </form>
        )}
      </Modal>
    </div>
  );
}
