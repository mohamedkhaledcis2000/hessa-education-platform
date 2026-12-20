"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { api, useApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, StatusBadge, Table, Textarea, fmtDateTime } from "@/components/ui";

export default function AssignmentDetail() {
  const { id } = useParams();
  const { t } = useLang();
  const { user } = useAuth();
  const { data: a, loading, error, reload } = useApi(`assignments/${id}`);
  const isTeacherSide = ["owner", "admin", "teacher"].includes(user.role);

  if (loading) return <Loading />;
  if (error) return <ErrorBox error={error} />;

  return (
    <div className="space-y-6">
      <PageHeader title={a.title} subtitle={`${a.group_name} · ${t("dueAt")}: ${fmtDateTime(a.due_at)} · ${t("maxGrade")}: ${a.max_grade}`} />
      <Card title={t("instructions")}>
        <p className="whitespace-pre-wrap text-sm">{a.instructions || "—"}</p>
        {a.attachment && <a className="mt-3 inline-block text-sm font-semibold text-brand-600" href={a.attachment} target="_blank" rel="noopener noreferrer">📎 {t("attachment")}</a>}
      </Card>
      {isTeacherSide ? <Submissions assignment={a} /> : <MyWork assignment={a} user={user} onDone={reload} />}
    </div>
  );
}

function MyWork({ assignment, user, onDone }) {
  const { t } = useLang();
  const ids = user.role === "parent" ? user.children.map((c) => c.id) : [user.student_id];
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [err, setErr] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setErr(null);
    const body = new FormData();
    body.append("text_answer", text);
    if (file) body.append("file", file);
    try {
      await api(`assignments/${assignment.id}/submit`, { method: "POST", body });
      setText("");
      setFile(null);
      onDone();
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <>
      {ids.map((sid) => {
        const mine = assignment.my_status?.[String(sid)];
        const name = user.role === "parent" ? user.children.find((c) => c.id === sid)?.name : user.full_name;
        return (
          <Card key={sid} title={name}>
            <div className="flex flex-wrap items-center gap-4 text-sm">
              <StatusBadge status={mine?.status} />
              {mine?.grade != null && <b>{mine.grade}/{assignment.max_grade}</b>}
            </div>
            {mine?.feedback && <p className="mt-3 rounded-xl bg-canvas p-3 text-sm"><b>{t("feedback")}:</b> {mine.feedback}</p>}
          </Card>
        );
      })}
      {user.role === "student" && assignment.my_status?.[String(user.student_id)]?.status !== "graded" && (
        <Card title={t("submit")}>
          <form onSubmit={submit} className="space-y-3">
            <Field label={t("yourAnswer")}><Textarea value={text} onChange={(e) => setText(e.target.value)} /></Field>
            <Field label={t("uploadFile")}><input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.doc,.docx" capture="environment" onChange={(e) => setFile(e.target.files[0])} /></Field>
            <ErrorBox error={err} />
            <Button disabled={!text && !file}>{t("submit")}</Button>
          </form>
        </Card>
      )}
    </>
  );
}

function Submissions({ assignment }) {
  const { t } = useLang();
  const { data, loading, reload } = useApi(`assignments/${assignment.id}/submissions`);
  const [grading, setGrading] = useState(null);
  const [form, setForm] = useState({ grade: "", feedback: "" });
  const [err, setErr] = useState(null);

  async function save(e) {
    e.preventDefault();
    setErr(null);
    try {
      await api(`submissions/${grading.submission.id}/grade`, { method: "POST", body: form });
      setGrading(null);
      reload();
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <Card title={t("submissions")}>
      {loading ? <Loading /> : (
        <Table data={data} columns={[
          { key: "student_name", label: t("name") },
          { key: "status", label: t("status"), render: (r) => <StatusBadge status={r.status} /> },
          { key: "at", label: t("date"), render: (r) => fmtDateTime(r.submission?.submitted_at) },
          { key: "grade", label: t("grade"), render: (r) => (r.submission?.grade != null ? `${r.submission.grade}/${assignment.max_grade}` : "—") },
          { key: "x", label: "", render: (r) => r.submission && (
            <Button size="sm" variant="secondary" onClick={() => { setForm({ grade: r.submission.grade ?? "", feedback: r.submission.feedback || "" }); setGrading(r); }}>{t("gradeIt")}</Button>
          ) },
        ]} />
      )}
      <Modal open={!!grading} title={`${t("gradeIt")} – ${grading?.student_name}`} onClose={() => setGrading(null)}>
        {grading && (
          <form onSubmit={save} className="space-y-3">
            {grading.submission.text_answer && <p className="whitespace-pre-wrap rounded-xl bg-canvas p-3 text-sm">{grading.submission.text_answer}</p>}
            {grading.submission.file && <a className="text-sm font-semibold text-brand-600" href={grading.submission.file} target="_blank" rel="noopener noreferrer">📎 {t("file")}</a>}
            <Field label={`${t("grade")} / ${assignment.max_grade}`}><Input type="number" step="0.5" min="0" max={assignment.max_grade} required value={form.grade} onChange={(e) => setForm({ ...form, grade: e.target.value })} /></Field>
            <Field label={t("feedback")}><Textarea value={form.feedback} onChange={(e) => setForm({ ...form, feedback: e.target.value })} /></Field>
            <ErrorBox error={err} />
            <Button>{t("save")}</Button>
          </form>
        )}
      </Modal>
    </Card>
  );
}
