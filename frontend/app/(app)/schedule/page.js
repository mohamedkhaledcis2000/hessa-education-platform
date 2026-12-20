"use client";

import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Input, Loading, Modal, PageHeader, StatusBadge, cx, hhmm } from "@/components/ui";

const iso = (d) => d.toISOString().slice(0, 10);

function startOfWeek(d) {
  // Weeks start on Saturday, as in most Egyptian centers.
  const x = new Date(d);
  const diff = (x.getDay() + 1) % 7;
  x.setDate(x.getDate() - diff);
  return x;
}

export default function SchedulePage() {
  const { t } = useLang();
  const { user } = useAuth();
  const [start, setStart] = useState(() => startOfWeek(new Date()));
  const end = new Date(start);
  end.setDate(end.getDate() + 6);
  const { data, loading, error, reload } = useApi("sessions", { date__gte: iso(start), date__lte: iso(end), page_size: 200 });
  const [selected, setSelected] = useState(null);
  const [reason, setReason] = useState("");
  const [err, setErr] = useState(null);
  const canCancel = ["owner", "admin", "teacher"].includes(user.role);

  const days = [...Array(7)].map((_, i) => {
    const d = new Date(start);
    d.setDate(d.getDate() + i);
    return d;
  });
  const sessions = rows(data);
  const weekdays = t("weekdays");
  const shift = (n) => {
    const d = new Date(start);
    d.setDate(d.getDate() + n);
    setStart(d);
  };

  async function cancel() {
    setErr(null);
    try {
      await api(`sessions/${selected.id}/cancel`, { method: "POST", body: { reason } });
      setSelected(null);
      setReason("");
      reload();
    } catch (e) {
      setErr(e);
    }
  }

  return (
    <div>
      <PageHeader title={t("schedule")} subtitle={`${iso(start)} → ${iso(end)}`}>
        <Button variant="secondary" onClick={() => shift(-7)}>{t("prev")}</Button>
        <Button variant="secondary" onClick={() => setStart(startOfWeek(new Date()))}>{t("today")}</Button>
        <Button variant="secondary" onClick={() => shift(7)}>{t("next")}</Button>
      </PageHeader>
      <ErrorBox error={error} />
      {loading ? <Loading /> : (
        <div className="grid gap-3 md:grid-cols-7">
          {days.map((d) => {
            const list = sessions.filter((s) => s.date === iso(d));
            const isToday = iso(d) === iso(new Date());
            return (
              <Card key={iso(d)} className={cx("p-3", isToday && "ring-2 ring-brand-500")}>
                <div className="mb-3 text-sm font-bold">{weekdays[(d.getDay() + 6) % 7]}<div className="text-xs font-normal text-muted">{d.toLocaleDateString("en-GB")}</div></div>
                <div className="space-y-2">
                  {list.map((s) => (
                    <button key={s.id} onClick={() => setSelected(s)}
                      className={cx("block w-full rounded-xl border-s-4 bg-canvas p-2 text-start text-xs",
                        s.status === "cancelled" ? "border-red-400 opacity-60 line-through" : "border-brand-500")}>
                      <div className="font-bold">{hhmm(s.start_time)} – {hhmm(s.end_time)}</div>
                      <div>{s.group_name}</div>
                      <div className="text-muted">{s.room_name || (s.online_link ? t("online") : "")}</div>
                    </button>
                  ))}
                  {!list.length && <div className="text-xs text-muted">—</div>}
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal open={!!selected} title={selected?.group_name} onClose={() => setSelected(null)}>
        {selected && (
          <div className="space-y-3 text-sm">
            <div>{selected.date} · {hhmm(selected.start_time)}–{hhmm(selected.end_time)}</div>
            <div>{t("teacher")}: {selected.teacher_name || "—"} · {t("room")}: {selected.room_name || "—"}</div>
            <StatusBadge status={selected.status} />
            {selected.online_link && <a className="block text-brand-600" href={selected.online_link} target="_blank" rel="noopener noreferrer">{t("online")}</a>}
            {canCancel && selected.status !== "cancelled" && (
              <div className="space-y-2 border-t border-line pt-3">
                <Input placeholder={t("reason")} value={reason} onChange={(e) => setReason(e.target.value)} />
                <Button variant="danger" onClick={cancel}>{t("cancelSession")}</Button>
              </div>
            )}
            <ErrorBox error={err} />
          </div>
        )}
      </Modal>
    </div>
  );
}
