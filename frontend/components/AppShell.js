"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { logout, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import { Loading, cx } from "./ui";

const NAV = {
  owner: ["dashboard", "students", "groups", "schedule", "attendance", "payments", "assignments", "materials", "teachers", "parents", "reports", "notifications", "settings"],
  admin: ["dashboard", "students", "groups", "schedule", "attendance", "payments", "assignments", "materials", "teachers", "parents", "reports", "notifications", "settings"],
  teacher: ["dashboard", "groups", "schedule", "attendance", "assignments", "materials", "notifications", "settings"],
  student: ["dashboard", "schedule", "assignments", "materials", "notifications", "settings"],
  parent: ["dashboard", "assignments", "attendance", "payments", "notifications", "settings"],
};

const ICONS = {
  dashboard: "▦", students: "◉", groups: "▤", schedule: "◷", attendance: "✓", payments: "◈", assignments: "✎",
  materials: "▣", teachers: "◎", parents: "◍", reports: "▥", notifications: "◔", settings: "⚙",
};

export default function AppShell({ children }) {
  const { user, loading } = useAuth();
  const { t, lang, setLang } = useLang();
  const pathname = usePathname();
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!user) return;
    api("notifications/unread_count").then((d) => setUnread(d.count)).catch(() => {});
  }, [user, pathname]);

  if (loading || !user) return <Loading />;
  const items = NAV[user.role] || [];

  return (
    <div className="flex min-h-screen">
      <aside className={cx(
        "fixed inset-y-0 start-0 z-40 w-64 shrink-0 border-e border-line bg-white p-4 transition md:static",
        !open && "max-md:ltr:-translate-x-full max-md:rtl:translate-x-full",
      )}>
        <div className="mb-8 flex items-center gap-2 px-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-lg font-extrabold text-white">E</div>
          <div>
            <div className="font-extrabold leading-tight">{t("appName")}</div>
            <div className="text-xs text-muted">{t(user.role === "parent" || user.role === "student" ? "home" : "dashboard")}</div>
          </div>
        </div>
        <nav className="space-y-1">
          {items.map((key) => {
            const href = `/${key}`;
            const active = pathname === href || pathname.startsWith(href + "/");
            return (
              <Link key={key} href={href} onClick={() => setOpen(false)}
                className={cx("flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-semibold",
                  active ? "bg-brand-50 text-brand-700" : "text-muted hover:bg-canvas")}>
                <span className="w-5 text-center">{ICONS[key]}</span>
                <span className="flex-1">{t(key === "dashboard" && (user.role === "student" || user.role === "parent") ? "home" : key)}</span>
                {key === "notifications" && unread > 0 && (
                  <span className="rounded-full bg-red-500 px-2 text-xs text-white">{unread}</span>
                )}
              </Link>
            );
          })}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-3 border-b border-line bg-white px-4 py-3 md:px-8">
          <button className="rounded-lg border border-line px-3 py-1 md:hidden" onClick={() => setOpen(!open)} aria-label="menu">☰</button>
          <div className="hidden text-sm text-muted md:block">{t("tagline")}</div>
          <div className="flex items-center gap-3">
            <button onClick={() => setLang(lang === "ar" ? "en" : "ar")}
              className="rounded-lg border border-line px-3 py-1 text-sm font-semibold">{lang === "ar" ? "EN" : "ع"}</button>
            <div className="text-end">
              <div className="text-sm font-bold">{user.full_name}</div>
              <div className="text-xs text-muted">{t(user.role)}</div>
            </div>
            <button onClick={logout} className="rounded-lg px-3 py-1 text-sm font-semibold text-red-600 hover:bg-red-50">{t("logout")}</button>
          </div>
        </header>
        <main className="flex-1 p-4 md:p-8">{children}</main>
      </div>
    </div>
  );
}
