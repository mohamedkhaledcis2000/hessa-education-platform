"use client";

import Link from "next/link";
import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import {
  Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Select, StatusBadge, Table, Tabs, Textarea, fmtDateTime,
} from "@/components/ui";

export default function AssignmentsPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const family = user.role === "student" || user.role === "parent";
  const kids = user.role === "parent" ? user.children : user.role === "student" ? [{ id: user.student_id, name: user.full_name }] : [];
  const [child, setChild] = useState(kids[0]?.id);
  const [filter, setFilter] = useState("all");
  const { data, loading, error, reload } = useApi("assignments");
  const groups = useApi(family ? null : "groups");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ group: "", title: "", instructions: "", due_at: "", max_grade: 10 });
  const [file, setFile] = useState(null);
  const [err, setErr] = useState(null);

  let list = rows(data);
  if (family) {
    list = list.map((a) => ({ ...a, mine: a.my_status?.[String(child)] }));
    if (filter === "todo") list = list.filter((a) => a.mine?.status === "not_started");
    if (filter === "submitted") list = list.filter((a) => ["submitted", "late"].includes(a.mine?.status));
    if (filter === "graded") list = list.filter((a) => a.mine?.status === "graded");
  }

  async function create(e) {
    e.preventDefault();
    setErr(null);
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => body.append(k, k === "due_at" ? new Date(v).toISOString() : v));
    if (file) body.append("attachment", file);
    try {
      await api("assignments", { method: "POST", body });
      setOpen(false);
      setForm({ group: "", title: "", instructions: "", due_at: "", max_grade: 10 });
      setFile(null);
      reload();
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div>
      <PageHeader title={t("assignments")}>
        {!family && <Button onClick={() => setOpen(true)}>+ {t("newAssignment")}</Button>}
      </PageHeader>
      {family && (
        <div className="flex flex-wrap gap-3">
          {kids.length > 1 && <Tabs value={child} onChange={setChild} tabs={kids.map((k) => ({ value: k.id, label: k.name }))} />}
          <Tabs value={filter} onChange={setFilter} tabs={[
            { value: "all", label: t("assignments") }, { value: "todo", label: t("toDo") },
            { value: "submitted", label: t("submitted") }, { value: "graded", label: t("graded") },
          ]} />
        </div>
      )}
      <ErrorBox error={error} />
      <Card>
        {loading ? <Loading /> : (
          <Table data={list} columns={[
            { key: "title", label: t("title"), render: (a) => <Link className="font-semibold text-brand-600" href={`/assignments/${a.id}`}>{a.title}</Link> },
            { key: "group_name", label: t("group") },
            { key: "due_at", label: t("dueAt"), render: (a) => fmtDateTime(a.due_at) },
            ...(family
              ? [
                  { key: "s", label: t("status"), render: (a) => <StatusBadge status={a.mine?.status} /> },
                  { key: "g", label: t("grade"), render: (a) => (a.mine?.grade != null ? `${a.mine.grade}/${a.max_grade}` : "—") },
                ]
              : [{ key: "submitted_count", label: t("submissions") }]),
          ]} />
        )}
      </Card>

      <Modal open={open} title={t("newAssignment")} onClose={() => setOpen(false)}>
        <form onSubmit={create} className="space-y-3">
          <Field label={t("group")}>
            <Select required placeholder="—" value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })}
              options={rows(groups.data).map((g) => ({ value: g.id, label: g.name }))} />
          </Field>
          <Field label={t("title")}><Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
          <Field label={t("instructions")}><Textarea value={form.instructions} onChange={(e) => setForm({ ...form, instructions: e.target.value })} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label={t("dueAt")}><Input type="datetime-local" required value={form.due_at} onChange={(e) => setForm({ ...form, due_at: e.target.value })} /></Field>
            <Field label={t("maxGrade")}><Input type="number" min="1" value={form.max_grade} onChange={(e) => setForm({ ...form, max_grade: e.target.value })} /></Field>
          </div>
          <Field label={t("attachment")}><input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx" onChange={(e) => setFile(e.target.files[0])} /></Field>
          <ErrorBox error={err} />
          <Button>{t("save")}</Button>
        </form>
      </Modal>
    </div>
  );
}
