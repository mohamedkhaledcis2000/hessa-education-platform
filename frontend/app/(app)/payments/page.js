"use client";

import { useState } from "react";
import { api, rows, useApi } from "@/lib/api";
import { isStaff, useAuth } from "@/lib/auth";
import { useLang } from "@/lib/i18n";
import {
  Button, Card, ErrorBox, Field, Input, Loading, Modal, PageHeader, Select, StatusBadge, Table, Tabs, fmtDate, fmtDateTime, money,
} from "@/components/ui";

const METHODS = ["cash", "card", "fawry", "instapay", "wallet"];

export default function PaymentsPage() {
  const { t } = useLang();
  const { user } = useAuth();
  const staff = isStaff(user);
  const [tab, setTab] = useState("open");
  const [search, setSearch] = useState("");
  const params = { search, ...(tab === "open" ? { status__in: "unpaid,partial" } : tab === "paid" ? { status: "paid" } : {}) };
  const invoices = useApi(tab === "receipts" ? null : "invoices", params);
  const payments = useApi(tab === "receipts" ? "payments" : null, { search });
  const [paying, setPaying] = useState(null);
  const [pay, setPay] = useState({ amount: "", method: "cash", reference: "" });
  const [receipt, setReceipt] = useState(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState(null);

  async function run(fn) {
    setErr(null);
    setMsg("");
    try {
      await fn();
    } catch (e) {
      setErr(e);
    }
  }

  const openPay = (inv) => {
    setPay({ amount: inv.balance, method: "cash", reference: "" });
    setPaying(inv);
  };

  return (
    <div>
      <PageHeader title={t("payments")}>
        {staff && (
          <>
            <Button variant="secondary" onClick={() => run(async () => {
              const r = await api("invoices/generate_monthly", { method: "POST", body: {} });
              setMsg(`${t("generateInvoices")}: ${r.created}`);
              invoices.reload();
            })}>{t("generateInvoices")}</Button>
            <Button variant="secondary" onClick={() => run(async () => {
              const r = await api("invoices/send_reminders", { method: "POST", body: {} });
              setMsg(`${t("sendReminders")}: ${r.sent}`);
            })}>{t("sendReminders")}</Button>
          </>
        )}
      </PageHeader>
      {msg && <div className="mb-4 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">✓ {msg}</div>}
      <ErrorBox error={err} />
      <Tabs value={tab} onChange={setTab} tabs={[
        { value: "open", label: t("unpaid") },
        { value: "paid", label: t("paid") },
        { value: "all", label: t("invoices") },
        ...(staff ? [{ value: "receipts", label: t("receipt") }] : []),
      ]} />
      <Card>
        <div className="mb-4 max-w-sm"><Input placeholder={t("search")} value={search} onChange={(e) => setSearch(e.target.value)} /></div>
        {tab === "receipts" ? (
          payments.loading ? <Loading /> : (
            <Table data={rows(payments.data)} onRowClick={setReceipt} columns={[
              { key: "receipt_number", label: t("receipt") },
              { key: "student_name", label: t("name") },
              { key: "invoice_description", label: t("details") },
              { key: "amount", label: t("amount"), render: (p) => money(p.amount) },
              { key: "method", label: t("method") },
              { key: "paid_at", label: t("date"), render: (p) => fmtDateTime(p.paid_at) },
            ]} />
          )
        ) : invoices.loading ? <Loading /> : (
          <Table data={rows(invoices.data)} columns={[
            { key: "student_name", label: t("name"), render: (i) => <div><b>{i.student_name}</b><div className="text-xs text-muted">{i.student_code}</div></div> },
            { key: "description", label: t("details"), render: (i) => <div>{i.description}{i.discount_reason && <div className="text-xs text-emerald-700">−{money(i.discount)} {i.discount_reason}</div>}</div> },
            { key: "total", label: t("total"), render: (i) => money(i.total) },
            { key: "balance", label: t("balance"), render: (i) => <b>{money(i.balance)}</b> },
            { key: "due_date", label: t("due"), render: (i) => fmtDate(i.due_date) },
            { key: "status", label: t("status"), render: (i) => <StatusBadge status={i.status} /> },
            ...(staff ? [{ key: "p", label: "", render: (i) => (i.status === "unpaid" || i.status === "partial") && (
              <Button size="sm" onClick={() => openPay(i)}>{t("pay")}</Button>
            ) }] : []),
          ]} />
        )}
      </Card>

      <Modal open={!!paying} title={`${t("pay")} – ${paying?.student_name}`} onClose={() => setPaying(null)}>
        {paying && (
          <form className="space-y-3" onSubmit={(e) => {
            e.preventDefault();
            run(async () => {
              const p = await api(`invoices/${paying.id}/pay`, { method: "POST", body: pay });
              setPaying(null);
              setReceipt(p);
              invoices.reload();
            });
          }}>
            <div className="text-sm text-muted">{paying.description} · {t("balance")}: <b className="text-ink">{money(paying.balance)}</b></div>
            <Field label={t("amount")}><Input type="number" step="0.01" min="0.01" max={paying.balance} required value={pay.amount} onChange={(e) => setPay({ ...pay, amount: e.target.value })} /></Field>
            <Field label={t("method")}><Select value={pay.method} onChange={(e) => setPay({ ...pay, method: e.target.value })} options={METHODS.map((m) => ({ value: m, label: t(m) }))} /></Field>
            {pay.method !== "cash" && <Field label="Reference"><Input value={pay.reference} onChange={(e) => setPay({ ...pay, reference: e.target.value })} /></Field>}
            <ErrorBox error={err} />
            <Button>{t("save")}</Button>
          </form>
        )}
      </Modal>

      <Modal open={!!receipt} title={t("receipt")} onClose={() => setReceipt(null)}>
        {receipt && (
          <div>
            <div className="print-area space-y-2 rounded-xl border border-line p-5 text-sm">
              <div className="text-center text-lg font-extrabold">{t("appName")}</div>
              <div className="text-center text-muted">{t("receipt")} #{receipt.receipt_number}</div>
              <hr className="border-line" />
              <div className="flex justify-between"><span>{t("name")}</span><b>{receipt.student_name}</b></div>
              <div className="flex justify-between"><span>{t("details")}</span><span>{receipt.invoice_description}</span></div>
              <div className="flex justify-between"><span>{t("method")}</span><span>{t(receipt.method)}</span></div>
              <div className="flex justify-between"><span>{t("date")}</span><span>{fmtDateTime(receipt.paid_at)}</span></div>
              <div className="flex justify-between text-lg"><span>{t("amount")}</span><b>{money(receipt.amount)}</b></div>
              <div className="text-xs text-muted">{receipt.received_by_name}</div>
            </div>
            <Button className="mt-4" onClick={() => window.print()}>{t("printReceipt")}</Button>
          </div>
        )}
      </Modal>
    </div>
  );
}
