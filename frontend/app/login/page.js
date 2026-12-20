"use client";

import { useEffect, useRef, useState } from "react";
import Logo from "@/components/Logo";
import { Button, Field, Input, cx } from "@/components/ui";
import { useLang } from "@/lib/i18n";

async function post(url, body) {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

function goHome() {
  // Full page load so the proxy sees the new session cookie.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  window.location.href = "/dashboard";
}

const ROLE_LOOK = {
  student: { icon: "👤", bg: "bg-pink-50" },
  parent: { icon: "👪", bg: "bg-amber-50" },
  teacher: { icon: "🖥️", bg: "bg-emerald-50" },
  owner: { icon: "★", bg: "bg-brand-50" },
  admin: { icon: "☎", bg: "bg-brand-50" },
};

export default function LoginPage() {
  const { t, lang, setLang } = useLang();
  const [mode, setMode] = useState("phone"); // phone | code | accounts | password
  const [phone, setPhone] = useState("");
  const [sentTo, setSentTo] = useState("");
  const [wait, setWait] = useState(0);
  const [code, setCode] = useState("");
  const [ticket, setTicket] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const codeRef = useRef(null);

  useEffect(() => {
    if (wait <= 0) return;
    const id = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(id);
  }, [wait]);

  async function run(fn) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } finally {
      setBusy(false);
    }
  }

  const sendCode = () => run(async () => {
    const r = await post("/api/auth/otp/request", { phone });
    if (!r.ok) return setError(r.status === 429 ? t("too_many_attempts") : r.data.phone?.[0] || t("error"));
    setSentTo(r.data.sent_to);
    setWait(r.data.resend_in);
    setCode("");
    setMode("code");
    setTimeout(() => codeRef.current?.focus(), 50);
  });

  const select = (account) => run(async () => {
    const r = await post("/api/auth/otp/select", { ticket, account: account.id });
    if (!r.ok) return setError(t("error"));
    goHome();
  });

  const verify = (value = code) => run(async () => {
    const r = await post("/api/auth/otp/verify", { phone, code: value });
    if (!r.ok) {
      setCode("");
      return setError(r.status === 429 ? t("too_many_attempts") : t("invalid_code"));
    }
    if (r.data.accounts.length === 1) {
      const sel = await post("/api/auth/otp/select", { ticket: r.data.ticket, account: r.data.accounts[0].id });
      if (sel.ok) return goHome();
      return setError(t("error"));
    }
    setTicket(r.data.ticket);
    setAccounts(r.data.accounts);
    setMode("accounts");
  });

  const passwordLogin = (e) => {
    e.preventDefault();
    run(async () => {
      const r = await post("/api/auth/login", form);
      if (r.ok) return goHome();
      setError(t(r.data.detail || "invalid_credentials"));
    });
  };

  return (
    <div className="grid min-h-screen md:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-brand-600 p-12 text-white md:flex md:flex-col md:justify-between">
        <div className="absolute -top-10 end-16 h-64 w-36 rounded-b-full bg-navy" />
        <div className="absolute end-0 top-24 h-24 w-16 rounded-s-2xl bg-navy" />
        <div className="relative"><Logo light size={40} /></div>
        <div className="relative">
          <h1 className="mb-4 text-5xl font-extrabold leading-tight">{t("welcome")}</h1>
          <p className="max-w-md text-lg text-brand-100">{t("welcomeSub")}</p>
        </div>
        <div className="relative text-sm text-brand-100">{t("tagline")}</div>
      </div>

      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center justify-between">
            <div className="md:hidden"><Logo /></div>
            <button type="button" onClick={() => setLang(lang === "ar" ? "en" : "ar")}
              className="ms-auto rounded-xl border border-line px-3 py-1.5 text-sm font-semibold">{lang === "ar" ? "English" : "العربية"}</button>
          </div>

          {mode === "phone" && (
            <form onSubmit={(e) => { e.preventDefault(); sendCode(); }} className="space-y-4">
              <h2 className="text-3xl font-extrabold">{t("signIn")}</h2>
              <Field label={t("mobileNumber")} hint={t("whatsappHint")}>
                <Input dir="ltr" type="tel" autoComplete="tel" required placeholder="0100 123 4567" value={phone}
                  onChange={(e) => setPhone(e.target.value.replace(/[^0-9+ ]/g, ""))} />
              </Field>
              {error && <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
              <Button className="w-full py-3" disabled={busy || phone.length < 8}>{t("sendCode")}</Button>
              <div className="flex items-center gap-3 text-sm text-muted"><hr className="flex-1 border-line" />{t("or")}<hr className="flex-1 border-line" /></div>
              <Button type="button" variant="secondary" className="w-full py-3" onClick={() => { setError(""); setMode("password"); }}>
                {t("signInPassword")}
              </Button>
            </form>
          )}

          {mode === "code" && (
            <div className="space-y-5">
              <button className="rounded-xl border border-line bg-white px-3 py-2" onClick={() => setMode("phone")} aria-label="back">
                {lang === "ar" ? "→" : "←"}
              </button>
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-50 text-2xl text-emerald-600">💬</div>
              <h2 className="text-3xl font-extrabold">{t("enterCode")}</h2>
              <p className="text-muted">{t("codeSent")} <span dir="ltr" className="font-semibold text-ink">{sentTo}</span></p>
              <button className="font-bold text-brand-600" onClick={() => setMode("phone")}>{t("changeNumber")}</button>
              <div className="relative" dir="ltr" onClick={() => codeRef.current?.focus()}>
                <input ref={codeRef} value={code} inputMode="numeric" autoComplete="one-time-code" maxLength={6}
                  aria-label={t("enterCode")}
                  className="absolute inset-0 opacity-0"
                  onChange={(e) => {
                    const v = e.target.value.replace(/\D/g, "").slice(0, 6);
                    setCode(v);
                    if (v.length === 6) verify(v);
                  }} />
                <div className="flex justify-between gap-2">
                  {[...Array(6)].map((_, i) => (
                    <div key={i} className={cx("flex h-16 w-14 items-center justify-center rounded-xl border bg-white text-2xl font-bold",
                      i === code.length ? "border-2 border-brand-600" : "border-line")}>{code[i] || ""}</div>
                  ))}
                </div>
              </div>
              <div className="text-sm text-muted">
                {wait > 0 ? `${t("resendIn")} 00:${String(wait).padStart(2, "0")}` : (
                  <button className="font-semibold text-brand-600" onClick={sendCode}>{t("resend")}</button>
                )}
              </div>
              {error && <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
              <Button className="w-full py-3" disabled={busy || code.length !== 6} onClick={() => verify()}>{t("verify")}</Button>
            </div>
          )}

          {mode === "accounts" && (
            <div className="space-y-4">
              <h2 className="text-3xl font-extrabold">{t("howContinue")}</h2>
              {accounts.map((a) => (
                <button key={a.id} disabled={busy} onClick={() => select(a)}
                  className="flex w-full items-center gap-4 rounded-2xl border border-line bg-white p-4 text-start hover:border-brand-600">
                  <span className={cx("flex h-14 w-14 items-center justify-center rounded-2xl text-2xl", ROLE_LOOK[a.role]?.bg)}>{ROLE_LOOK[a.role]?.icon}</span>
                  <span>
                    <span className="block text-lg font-bold">{t(a.role)}</span>
                    <span className="block text-sm text-muted">{a.role === "student" ? t("studentDesc") : a.detail || a.name}</span>
                  </span>
                </button>
              ))}
              {error && <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
            </div>
          )}

          {mode === "password" && (
            <form onSubmit={passwordLogin} className="space-y-4">
              <h2 className="text-3xl font-extrabold">{t("signIn")}</h2>
              <Field label={t("emailOrUsername")}>
                <Input autoComplete="username" required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
              </Field>
              <Field label={t("password")}>
                <Input type="password" autoComplete="current-password" required value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })} />
              </Field>
              {error && <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
              <Button className="w-full py-3" disabled={busy}>{busy ? t("signingIn") : t("signIn")}</Button>
              <Button type="button" variant="secondary" className="w-full py-3" onClick={() => { setError(""); setMode("phone"); }}>
                {t("signInPhone")}
              </Button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
