import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { ownerApi, billingApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { BillView, OwnerSessionSummary, SessionOrder } from "../../types/api";

interface Detail extends OwnerSessionSummary {
  orders: SessionOrder[];
  bill: BillView | null;
}

/** Guest sessions, bill requests and counter payments (Phases 5 and 6). Sessions are never merged. */
export default function SessionsPage() {
  const [status, setStatus] = useState("ACTIVE");
  const [sessions, setSessions] = useState<OwnerSessionSummary[]>([]);
  const [requests, setRequests] = useState<{ id: string; session_id?: string; table_number: string | null; status: string }[]>([]);
  const [openId, setOpenId] = useState<string | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("CASH");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function loadList() {
    try {
      setSessions(await ownerApi.sessions(status));
      setRequests(await billingApi.billRequests());
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function loadDetail(id: string) {
    setError(null);
    try {
      setDetail(await ownerApi.sessionDetail(id));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    loadList();
  }, [status]);

  async function act(action: () => Promise<unknown>, message: string) {
    setError(null);
    setNotice(null);
    try {
      await action();
      setNotice(message);
      await loadList();
      if (openId) await loadDetail(openId);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  function open(id: string) {
    setOpenId(id);
    loadDetail(id);
  }

  return (
    <div className="max-w-4xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Guest sessions and bills</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Bill requests">
        {requests.length === 0 && <p className="text-sm text-slate-600">No open bill requests.</p>}
        <ul className="divide-y divide-slate-200 text-sm">
          {requests.map((r) => (
            <li key={r.id} className="flex items-center justify-between py-2">
              <span>Table {r.table_number ?? "—"} asked for the bill · {r.status.toLowerCase()}</span>
              <div className="flex gap-2">
                {r.status === "PENDING" && (
                  <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => act(() => billingApi.advanceBillRequest(r.id, "PROCESSING"), "Request taken.")}>
                    Taking it
                  </Button>
                )}
                {r.status === "PROCESSING" && (
                  <Button className="px-3 py-1 text-xs" onClick={() => act(() => billingApi.advanceBillRequest(r.id, "COMPLETED"), "Request completed.")}>
                    Done
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </StatusCard>

      <label className="block text-sm">
        Show{" "}
        <select className="rounded-md border border-slate-300 bg-white px-2 py-1" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="ACTIVE">active</option>
          <option value="EXPIRED">ended (idle 24 hours)</option>
          <option value="COMPLETED">completed</option>
        </select>
      </label>

      <StatusCard title="Sessions">
        {sessions.length === 0 && <p className="text-sm text-slate-600">No sessions.</p>}
        <ul className="divide-y divide-slate-200 text-sm">
          {sessions.map((s) => (
            <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <span>{s.table_number ? `Table ${s.table_number}` : "Self-service"} · {s.order_count} order(s) · ₹{s.running_total}</span>
              <button type="button" className="text-blue-700 underline" onClick={() => open(s.id)}>Open</button>
              <Link className="text-blue-700 underline" to={`/owner/bill/${s.id}`}>Print bill</Link>
            </li>
          ))}
        </ul>
      </StatusCard>

      {detail && (
        <StatusCard title={`${detail.table_number ? `Table ${detail.table_number}` : "Self-service"} · ${detail.status.toLowerCase()}`}>
          <div className="space-y-4 text-sm">
            <ul className="space-y-2">
              {detail.orders.map((o) => (
                <li key={o.order_id} className="rounded-md border border-slate-200 p-2">
                  <div className="flex justify-between font-medium"><span>Order #{o.display_number}</span><span>{o.status}</span></div>
                  {o.items.map((item, i) => (
                    <div key={i}>{item.quantity} × {item.name}{item.options.length ? ` (${item.options.join(", ")})` : ""} — ₹{item.line_total}</div>
                  ))}
                </li>
              ))}
            </ul>

            {detail.bill ? (
              <div className="rounded-md bg-slate-50 p-3">
                <div className="font-medium">Bill: ₹{detail.bill.total} · paid ₹{detail.bill.paid} · balance ₹{detail.bill.balance} · {detail.bill.status.toLowerCase()}</div>
                {detail.bill.status === "ISSUED" && (
                  <div className="mt-3 flex flex-wrap items-end gap-2">
                    <Field label="Amount (₹)">
                      <TextInput className="w-28" inputMode="decimal" value={amount} placeholder={detail.bill.balance} onChange={(e) => setAmount(e.target.value)} />
                    </Field>
                    <Field label="Paid by">
                      <select className="rounded-md border border-slate-300 bg-white px-2 py-2" value={method} onChange={(e) => setMethod(e.target.value)}>
                        <option value="CASH">Cash</option>
                        <option value="CARD">Card</option>
                        <option value="UPI_COUNTER">UPI at counter</option>
                      </select>
                    </Field>
                    <Button onClick={() => act(() => billingApi.recordPayment(detail.bill!.id, amount || detail.bill!.balance, method), "Payment recorded.")}>
                      Record payment
                    </Button>
                    {detail.bill.payments.length === 0 && (
                      <div className="flex items-end gap-2">
                        <Field label="Reason to void">
                          <TextInput value={reason} onChange={(e) => setReason(e.target.value)} />
                        </Field>
                        <Button variant="danger" disabled={!reason.trim()} onClick={() => act(() => billingApi.voidBill(detail.bill!.id, reason.trim()), "Bill voided.")}>
                          Void bill
                        </Button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              detail.status === "ACTIVE" && (
                <Button onClick={() => act(() => billingApi.issueBill(detail.id), "Bill issued. New orders are now closed for this session.")}>
                  Issue bill
                </Button>
              )
            )}

            {detail.bill && (
              <a href={`/owner/sessions/${detail.id}/print`} target="_blank" rel="noreferrer" className="text-sm text-blue-700 underline">
                Print bill
              </a>
            )}
            {detail.status === "ACTIVE" && (
              <Button variant="ghost" onClick={() => act(() => billingApi.closeSession(detail.id), "Session closed. The guest's device can no longer order from it.")}>
                Close session (after payment)
              </Button>
            )}
          </div>
        </StatusCard>
      )}
    </div>
  );
}
