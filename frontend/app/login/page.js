"use client";

import { useState } from "react";
import { Button, Field, Input } from "@/components/ui";
import { useLang } from "@/lib/i18n";

export default function LoginPage() {
  const { t, lang, setLang } = useLang();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(form),
    });
    if (res.ok) {
      // Full page load so the proxy sees the new session cookie.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.href = "/dashboard";
      return;
    }
    const data = await res.json().catch(() => ({}));
    setError(t(data.detail || "invalid_credentials"));
    setBusy(false);
  }

  return (
    <div className="grid min-h-screen md:grid-cols-2">
      <div className="hidden flex-col justify-between bg-brand-600 p-12 text-white md:flex">
        <div className="text-2xl font-extrabold">{t("appName")}</div>
        <div>
          <h1 className="mb-4 text-4xl font-extrabold leading-tight">{t("tagline")}</h1>
          <p className="max-w-md text-brand-100">
            {lang === "ar"
              ? "التسجيل، الجداول، الحضور، الرسوم، الواجبات والتواصل مع أولياء الأمور — في منصة واحدة."
              : "Enrollment, timetables, attendance, fees, homework and parent updates — in one platform."}
          </p>
        </div>
        <div className="text-sm text-brand-100">© Education Center Platform</div>
      </div>
      <div className="flex items-center justify-center p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-2xl font-extrabold">{t("signIn")}</h2>
            <button type="button" onClick={() => setLang(lang === "ar" ? "en" : "ar")}
              className="rounded-lg border border-line px-3 py-1 text-sm">{lang === "ar" ? "EN" : "ع"}</button>
          </div>
          <Field label={t("username")}>
            <Input autoComplete="username" required value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })} />
          </Field>
          <Field label={t("password")}>
            <Input type="password" autoComplete="current-password" required value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </Field>
          {error && <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
          <Button className="w-full" disabled={busy}>{busy ? t("signingIn") : t("signIn")}</Button>
        </form>
      </div>
    </div>
  );
}
