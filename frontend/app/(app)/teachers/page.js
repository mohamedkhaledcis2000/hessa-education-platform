"use client";

import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Select, Table } from "@/components/ui";

export default function TeachersPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const { data, loading, reload } = useApi("teachers");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ first_name: "", last_name: "", username: "", phone: "", email: "", specialization: "", pay_type: "per_session", pay_rate: 0 });
  const [created, setCreated] = useState(null);
  const [err, setErr] = useState(null);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function save(e) {
    e.preventDefault();
    setErr(null);
    const { first_name, last_name, username, phone, email, ...rest } = form;
    try {
      setCreated(await api("teachers", { method: "POST", body: { ...rest, user: { first_name, last_name, username, phone, email } } }));
      reload();
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div>
      <PageHeader title={t("teachers")}>
        {isStaff(user) && <Button onClick={() => { setCreated(null); setOpen(true); }}>+ {t("addTeacher")}</Button>}
      </PageHeader>
      <Card>
        {loading ? <Loading /> : (
          <Table data={rows(data)} columns={[
            { key: "name", label: t("name"), render: (x) => <b>{x.user.full_name}</b> },
            { key: "specialization", label: t("specialization") },
            { key: "phone", label: t("phone"), render: (x) => x.user.phone || "—" },
            { key: "pay", label: t("price"), render: (x) => `${x.pay_rate} · ${x.pay_type === "percentage" ? "%" : "/session"}` },
          ]} />
        )}
      </Card>
      <Modal open={open} title={t("addTeacher")} onClose={() => setOpen(false)}>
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
            <Field label={t("phone")}><Input value={form.phone} onChange={set("phone")} /></Field>
            <Field label={t("email")}><Input type="email" value={form.email} onChange={set("email")} /></Field>
            <Field label={t("specialization")}><Input value={form.specialization} onChange={set("specialization")} /></Field>
            <Field label="Pay"><Select value={form.pay_type} onChange={set("pay_type")} options={[{ value: "per_session", label: "Per session" }, { value: "percentage", label: "% of revenue" }]} /></Field>
            <Field label="Rate"><Input type="number" min="0" value={form.pay_rate} onChange={set("pay_rate")} /></Field>
            <div className="sm:col-span-2"><ErrorBox error={err} /></div>
            <Button className="sm:col-span-2">{t("save")}</Button>
          </form>
        )}
      </Modal>
    </div>
  );
}
