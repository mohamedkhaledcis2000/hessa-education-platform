"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Button, Card, ErrorBox, Field, Input, PageHeader, Select } from "@/components/ui";

export default function SettingsPage() {
  const { t, lang, setLang } = useLang();
  const { user } = useAuth();
  const [form, setForm] = useState({ old_password: "", new_password: "" });
  const [ok, setOk] = useState(false);
  const [err, setErr] = useState(null);

  async function change(e) {
    e.preventDefault();
    setErr(null);
    setOk(false);
    try {
      await api("auth/change-password", { method: "POST", body: form });
      setOk(true);
      setForm({ old_password: "", new_password: "" });
    } catch (e2) {
      setErr(e2);
    }
  }

  return (
    <div className="max-w-xl space-y-6">
      <PageHeader title={t("settings")} subtitle={`${user.full_name} · ${user.username}`} />
      <Card title={t("language")}>
        <Select value={lang} onChange={(e) => setLang(e.target.value)} options={[{ value: "ar", label: "العربية" }, { value: "en", label: "English" }]} />
      </Card>
      <Card title={t("changePassword")}>
        <form onSubmit={change} className="space-y-3">
          <Field label={t("oldPassword")}><Input type="password" autoComplete="current-password" required value={form.old_password} onChange={(e) => setForm({ ...form, old_password: e.target.value })} /></Field>
          <Field label={t("newPassword")} hint="10+ characters"><Input type="password" autoComplete="new-password" minLength={10} required value={form.new_password} onChange={(e) => setForm({ ...form, new_password: e.target.value })} /></Field>
          {ok && <div className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">✓ {t("saved")}</div>}
          <ErrorBox error={err} />
          <Button>{t("save")}</Button>
        </form>
      </Card>
    </div>
  );
}
