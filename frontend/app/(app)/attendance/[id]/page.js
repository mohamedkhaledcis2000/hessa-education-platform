"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { api, useApi } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Loading, PageHeader, cx, hhmm } from "@/components/ui";

const STATUSES = ["present", "late", "absent", "excused"];
const COLORS = { present: "bg-emerald-600", late: "bg-amber-500", absent: "bg-red-600", excused: "bg-slate-500" };

export default function TakeAttendance() {
  const { id } = useParams();
  const { t } = useLang();
  const { data, loading, error, reload } = useApi(`sessions/${id}/attendance`);
  const [edits, setEdits] = useState({});
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState(null);

  if (loading) return <Loading />;
  if (error) return <ErrorBox error={error} />;
  const { session, roster } = data;
  // Saved marks from the server, with the teacher's unsaved taps on top.
  const marks = { ...Object.fromEntries(roster.map((r) => [r.student, r.status])), ...edits };
  const setMarks = setEdits;

  async function save() {
    setErr(null);
    try {
      const records = Object.entries(marks).filter(([, s]) => s).map(([student, status]) => ({ student: Number(student), status }));
      await api(`sessions/${id}/attendance`, { method: "POST", body: { records } });
      setSaved(true);
      setEdits({});
      reload();
    } catch (e) {
      setErr(e);
    }
  }

  return (
    <div>
      <PageHeader title={session.group_name} subtitle={`${session.date} · ${hhmm(session.start_time)}–${hhmm(session.end_time)} · ${session.room_name || ""}`}>
        <Button variant="secondary" onClick={() => setMarks(Object.fromEntries(roster.map((r) => [r.student, "present"])))}>{t("allPresent")}</Button>
        <Button onClick={save}>{t("save")}</Button>
      </PageHeader>
      {saved && <div className="mb-4 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">✓ {t("saved")}</div>}
      <ErrorBox error={err} />
      <Card>
        <ul className="divide-y divide-line">
          {roster.map((r) => (
            <li key={r.student} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <div>
                <div className="font-semibold">{r.student_name}</div>
                <div className="text-xs text-muted">{r.student_code}</div>
              </div>
              <div className="flex gap-1">
                {STATUSES.map((s) => (
                  <button key={s} onClick={() => { setSaved(false); setMarks({ ...marks, [r.student]: s }); }}
                    className={cx("rounded-lg px-3 py-1.5 text-xs font-semibold",
                      marks[r.student] === s ? `${COLORS[s]} text-white` : "bg-canvas text-muted")}>
                    {t(s)}
                  </button>
                ))}
              </div>
            </li>
          ))}
          {!roster.length && <li className="py-6 text-center text-sm text-muted">{t("noData")}</li>}
        </ul>
      </Card>
    </div>
  );
}
