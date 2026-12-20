"use client";

import { useLang } from "@/lib/i18n";

export const cx = (...c) => c.filter(Boolean).join(" ");

export function Card({ className, children, title, action }) {
  return (
    <section className={cx("rounded-2xl border border-line bg-white p-5 shadow-sm", className)}>
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between gap-3">
          {title && <h2 className="text-base font-bold">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function Button({ variant = "primary", size = "md", className, ...props }) {
  const styles = {
    primary: "bg-brand-600 text-white hover:bg-brand-700",
    secondary: "bg-white text-ink border border-line hover:bg-canvas",
    danger: "bg-red-600 text-white hover:bg-red-700",
    ghost: "text-brand-600 hover:bg-brand-50",
  };
  const sizes = { sm: "px-3 py-1.5 text-sm", md: "px-4 py-2 text-sm" };
  return (
    <button
      className={cx("inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition disabled:opacity-50",
        styles[variant], sizes[size], className)}
      {...props}
    />
  );
}

export function Field({ label, children, hint }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-semibold text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

const inputClass = "w-full rounded-xl border border-line bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100";

export function Input(props) {
  return <input className={inputClass} {...props} />;
}

export function Textarea(props) {
  return <textarea className={inputClass} rows={3} {...props} />;
}

export function Select({ options = [], placeholder, ...props }) {
  return (
    <select className={inputClass} {...props}>
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((o) => (
        <option key={o.value} value={o.value}>{o.label}</option>
      ))}
    </select>
  );
}

const badgeColors = {
  green: "bg-emerald-50 text-emerald-700",
  red: "bg-red-50 text-red-700",
  amber: "bg-amber-50 text-amber-700",
  blue: "bg-brand-50 text-brand-700",
  gray: "bg-slate-100 text-slate-600",
};

const statusColor = {
  active: "green", paid: "green", present: "green", graded: "green", done: "green", submitted: "blue",
  unpaid: "red", absent: "red", missed: "red", cancelled: "red", dropped: "gray", void: "gray",
  partial: "amber", late: "amber", waitlisted: "amber", not_started: "gray", scheduled: "blue", makeup: "amber", excused: "gray",
};

export function Badge({ color, children }) {
  return <span className={cx("inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold", badgeColors[color] || badgeColors.gray)}>{children}</span>;
}

export function StatusBadge({ status }) {
  const { t } = useLang();
  if (!status) return <span className="text-muted">—</span>;
  return <Badge color={statusColor[status]}>{t(status)}</Badge>;
}

export function Stat({ label, value, hint, tone = "blue" }) {
  const ring = { blue: "bg-brand-50 text-brand-600", green: "bg-emerald-50 text-emerald-600", red: "bg-red-50 text-red-600", amber: "bg-amber-50 text-amber-600" };
  return (
    <div className="rounded-2xl border border-line bg-white p-5 shadow-sm">
      <div className={cx("mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl text-lg", ring[tone])}>●</div>
      <div className="text-2xl font-extrabold">{value ?? "—"}</div>
      <div className="text-sm text-muted">{label}</div>
      {hint && <div className="mt-1 text-xs text-muted">{hint}</div>}
    </div>
  );
}

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-extrabold">{title}</h1>
        {subtitle && <p className="text-sm text-muted">{subtitle}</p>}
      </div>
      <div className="flex flex-wrap gap-2">{children}</div>
    </div>
  );
}

export function Table({ columns, data, empty, onRowClick }) {
  const { t } = useLang();
  if (!data?.length) return <Empty>{empty || t("noData")}</Empty>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-line text-start text-xs uppercase text-muted">
            {columns.map((c) => (
              <th key={c.key} className="px-3 py-2 text-start font-semibold">{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, i) => (
            <tr key={row.id ?? i} onClick={onRowClick ? () => onRowClick(row) : undefined}
              className={cx("border-b border-line last:border-0", onRowClick && "cursor-pointer hover:bg-canvas")}>
              {columns.map((c) => (
                <td key={c.key} className="px-3 py-2.5 align-middle">{c.render ? c.render(row) : row[c.key] ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Empty({ children }) {
  return <div className="rounded-xl border border-dashed border-line p-8 text-center text-sm text-muted">{children}</div>;
}

export function Loading() {
  const { t } = useLang();
  return <div className="p-8 text-center text-sm text-muted">{t("loading")}</div>;
}

export function ErrorBox({ error }) {
  const { t } = useLang();
  if (!error) return null;
  return <div className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error.message || t("error")}</div>;
}

export function Modal({ open, title, onClose, children }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4" onClick={onClose}>
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-lg font-bold">{title}</h3>
          <button onClick={onClose} className="text-xl text-muted" aria-label="close">×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="mb-4 inline-flex rounded-xl border border-line bg-white p-1">
      {tabs.map((tab) => (
        <button key={tab.value} onClick={() => onChange(tab.value)}
          className={cx("rounded-lg px-3 py-1.5 text-sm font-semibold", value === tab.value ? "bg-brand-600 text-white" : "text-muted")}>
          {tab.label}
        </button>
      ))}
    </div>
  );
}

export const money = (v) => `${Number(v || 0).toLocaleString("en-US", { maximumFractionDigits: 2 })} EGP`;
export const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("en-GB") : "—");
export const fmtDateTime = (d) => (d ? new Date(d).toLocaleString("en-GB", { dateStyle: "short", timeStyle: "short" }) : "—");
export const hhmm = (t) => (t ? t.slice(0, 5) : "");
