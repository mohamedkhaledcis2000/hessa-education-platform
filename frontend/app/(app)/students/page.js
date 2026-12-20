"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Table, Textarea } from "@/components/ui";

const EMPTY = { first_name: "", last_name: "", username: "", phone: "", student_code: "", grade: "", school: "", date_of_birth: "", notes: "", parental_consent: false };

export default function StudentsPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [grade, setGrade] = useState("");
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi("students", { search, grade, page });
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [result, setResult] = useState(null);
  const [saveError, setSaveError] = useState(null);

  async function save(e) {
    e.preventDefault();
    setSaveError(null);
    try {
      const { first_name, last_name, username, phone, ...profile } = form;
      const created = await api("students", {
        method: "POST",
        body: { ...profile, date_of_birth: profile.date_of_birth || null, user: { first_name, last_name, username, phone } },
      });
      setResult(created);
      setForm(EMPTY);
      reload();
    } catch (err) {
      setSaveError(err);
    }
  }

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  return (
    <div>
      <PageHeader title={t("students")} subtitle={data ? `${data.count}` : ""}>
        {isStaff(user) && <Button onClick={() => { setResult(null); setOpen(true); }}>+ {t("addStudent")}</Button>}
      </PageHeader>
      <Card>
        <div className="mb-4 grid gap-3 sm:grid-cols-3">
          <Input placeholder={t("search")} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
          <Input placeholder={t("grade")} value={grade} onChange={(e) => { setGrade(e.target.value); setPage(1); }} />
        </div>
        <ErrorBox error={error} />
        {loading ? <Loading /> : (
          <Table data={rows(data)} onRowClick={(s) => router.push(`/students/${s.id}`)} columns={[
            { key: "student_code", label: t("code") },
            { key: "name", label: t("name"), render: (s) => <b>{s.user.full_name}</b> },
            { key: "grade", label: t("grade") },
            { key: "phone", label: t("phone"), render: (s) => s.parents[0]?.phone || s.user.phone || "—" },
            { key: "groups", label: t("groups"), render: (s) => s.groups.filter((g) => g.status === "active").map((g) => g.name).join("، ") || "—" },
          ]} />
        )}
        {data && (data.next || data.previous) && (
          <div className="mt-4 flex justify-center gap-2">
            <Button variant="secondary" size="sm" disabled={!data.previous} onClick={() => setPage(page - 1)}>{t("prev")}</Button>
            <Button variant="secondary" size="sm" disabled={!data.next} onClick={() => setPage(page + 1)}>{t("next")}</Button>
          </div>
        )}
      </Card>

      <Modal open={open} title={t("addStudent")} onClose={() => setOpen(false)}>
        {result ? (
          <div className="space-y-3">
            <p className="font-semibold">{result.user.full_name} – {result.student_code}</p>
            <p className="text-sm text-muted">{t("username")}: <b className="text-ink">{result.user.username}</b></p>
            <p className="text-sm text-muted">{t("initialPassword")}:</p>
            <code className="block rounded-xl bg-canvas p-3 text-lg font-bold">{result.initial_password}</code>
            <Button onClick={() => setOpen(false)}>{t("close")}</Button>
          </div>
        ) : (
          <form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
            <Field label={t("firstName")}><Input required value={form.first_name} onChange={set("first_name")} /></Field>
            <Field label={t("lastName")}><Input value={form.last_name} onChange={set("last_name")} /></Field>
            <Field label={t("username")}><Input required value={form.username} onChange={set("username")} /></Field>
            <Field label={t("code")}><Input required value={form.student_code} onChange={set("student_code")} /></Field>
            <Field label={t("grade")}><Input value={form.grade} onChange={set("grade")} /></Field>
            <Field label={t("school")}><Input value={form.school} onChange={set("school")} /></Field>
            <Field label={t("phone")}><Input value={form.phone} onChange={set("phone")} /></Field>
            <Field label="Date of birth"><Input type="date" value={form.date_of_birth} onChange={set("date_of_birth")} /></Field>
            <div className="sm:col-span-2"><Field label={t("notes")}><Textarea value={form.notes} onChange={set("notes")} /></Field></div>
            <label className="flex items-center gap-2 text-sm sm:col-span-2">
              <input type="checkbox" checked={form.parental_consent} onChange={set("parental_consent")} />
              Parental consent for storing the student&apos;s data / موافقة ولي الأمر
            </label>
            <div className="sm:col-span-2"><ErrorBox error={saveError} /></div>
            <div className="flex gap-2 sm:col-span-2">
              <Button>{t("save")}</Button>
              <Button type="button" variant="secondary" onClick={() => setOpen(false)}>{t("cancel")}</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
