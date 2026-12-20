"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Select, Table, money } from "@/components/ui";

const EMPTY = { name: "", subject: "", teacher: "", room: "", capacity: 20, pricing_type: "monthly", price: 0, online_link: "" };

export default function GroupsPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const router = useRouter();
  const [search, setSearch] = useState("");
  const groups = useApi("groups", { search });
  const subjects = useApi(isStaff(user) ? "subjects" : null);
  const teachers = useApi(isStaff(user) ? "teachers" : null);
  const rooms = useApi(isStaff(user) ? "rooms" : null);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [err, setErr] = useState(null);
  const [newSubject, setNewSubject] = useState({ name: "", level: "" });

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function save(e) {
    e.preventDefault();
    setErr(null);
    try {
      await api("groups", {
        method: "POST",
        body: { ...form, teacher: form.teacher || null, room: form.room || null, online_link: form.online_link || "" },
      });
      setOpen(false);
      setForm(EMPTY);
      groups.reload();
    } catch (e2) {
      setErr(e2);
    }
  }

  async function addSubject() {
    try {
      const s = await api("subjects", { method: "POST", body: newSubject });
      setNewSubject({ name: "", level: "" });
      subjects.reload();
      setForm({ ...form, subject: s.id });
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div>
      <PageHeader title={t("groups")}>
        {isStaff(user) && <Button onClick={() => setOpen(true)}>+ {t("addGroup")}</Button>}
      </PageHeader>
      <Card>
        <div className="mb-4 max-w-sm"><Input placeholder={t("search")} value={search} onChange={(e) => setSearch(e.target.value)} /></div>
        {groups.loading ? <Loading /> : (
          <Table data={rows(groups.data)} onRowClick={(g) => router.push(`/groups/${g.id}`)} columns={[
            { key: "name", label: t("group"), render: (g) => <b>{g.name}</b> },
            { key: "subject_name", label: t("subject") },
            { key: "teacher_name", label: t("teacher") },
            { key: "room_name", label: t("room") },
            { key: "seats", label: t("capacity"), render: (g) => (
              <div className="min-w-24">
                <div className="mb-1 text-xs">{g.active_count}/{g.capacity}{g.waitlist_count ? ` · +${g.waitlist_count} ${t("waitlist")}` : ""}</div>
                <div className="h-1.5 rounded bg-line"><div className="h-1.5 rounded bg-brand-500" style={{ width: `${Math.min(100, (100 * g.active_count) / g.capacity)}%` }} /></div>
              </div>
            ) },
            { key: "price", label: t("price"), render: (g) => money(g.price) },
          ]} />
        )}
      </Card>

      <Modal open={open} title={t("addGroup")} onClose={() => setOpen(false)}>
        <form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
          <div className="sm:col-span-2"><Field label={t("name")}><Input required value={form.name} onChange={set("name")} /></Field></div>
          <Field label={t("subject")}>
            <Select required placeholder="—" value={form.subject} onChange={set("subject")}
              options={rows(subjects.data).map((s) => ({ value: s.id, label: `${s.name} ${s.level}` }))} />
          </Field>
          <div className="flex items-end gap-1">
            <Input placeholder={`+ ${t("subject")}`} value={newSubject.name} onChange={(e) => setNewSubject({ ...newSubject, name: e.target.value })} />
            <Input placeholder={t("grade")} value={newSubject.level} onChange={(e) => setNewSubject({ ...newSubject, level: e.target.value })} />
            <Button type="button" size="sm" variant="secondary" disabled={!newSubject.name} onClick={addSubject}>+</Button>
          </div>
          <Field label={t("teacher")}>
            <Select placeholder="—" value={form.teacher} onChange={set("teacher")}
              options={rows(teachers.data).map((x) => ({ value: x.user.id, label: x.user.full_name }))} />
          </Field>
          <Field label={t("room")}>
            <Select placeholder="—" value={form.room} onChange={set("room")} options={rows(rooms.data).map((r) => ({ value: r.id, label: r.name }))} />
          </Field>
          <Field label={t("capacity")}><Input type="number" min="1" value={form.capacity} onChange={set("capacity")} /></Field>
          <Field label={t("price")}>
            <div className="flex gap-1">
              <Input type="number" min="0" step="0.01" value={form.price} onChange={set("price")} />
              <Select value={form.pricing_type} onChange={set("pricing_type")} options={[
                { value: "monthly", label: "Monthly" }, { value: "per_session", label: "Per session" }, { value: "per_course", label: "Per course" },
              ]} />
            </div>
          </Field>
          <div className="sm:col-span-2"><Field label={t("online")}><Input type="url" value={form.online_link} onChange={set("online_link")} /></Field></div>
          <div className="sm:col-span-2"><ErrorBox error={err} /></div>
          <div className="flex gap-2 sm:col-span-2"><Button>{t("save")}</Button></div>
        </form>
      </Modal>
    </div>
  );
}
