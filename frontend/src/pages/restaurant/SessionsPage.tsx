import { useEffect, useState } from "react";
import StatusCard from "../../components/StatusCard";
import { ErrorBanner } from "../../components/Form";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { OwnerSessionSummary, SessionOrder } from "../../types/api";

/**
 * Read-only view of guest sessions (D-047). Each guest's orders are shown separately;
 * sessions at the same table are never merged. Bill and closing come in Phase 6.
 */
export default function SessionsPage() {
  const [status, setStatus] = useState("ACTIVE");
  const [sessions, setSessions] = useState<OwnerSessionSummary[]>([]);
  const [openId, setOpenId] = useState<string | null>(null);
  const [orders, setOrders] = useState<SessionOrder[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    ownerApi
      .sessions(status)
      .then(setSessions)
      .catch((err) => setError(errorMessage(err)));
  }, [status]);

  async function open(id: string) {
    setOpenId(id);
    setError(null);
    try {
      const detail = await ownerApi.sessionDetail(id);
      setOrders(detail.orders);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div className="max-w-4xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Guest sessions</h1>
      <ErrorBanner message={error} />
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
              <span>
                {s.table_number ? `Table ${s.table_number}` : "Self-service"} · {s.order_count} order(s) · ₹{s.running_total}
              </span>
              <button type="button" className="text-blue-700 underline" onClick={() => open(s.id)}>View orders</button>
            </li>
          ))}
        </ul>
      </StatusCard>

      {openId && (
        <StatusCard title="Orders in this session (shown separately)">
          {orders.length === 0 && <p className="text-sm text-slate-600">No orders yet.</p>}
          <ul className="space-y-3 text-sm">
            {orders.map((o) => (
              <li key={o.order_id} className="rounded-md border border-slate-200 p-3">
                <div className="flex justify-between font-medium">
                  <span>Order #{o.display_number}</span>
                  <span>{o.status}</span>
                </div>
                <ul className="mt-1">
                  {o.items.map((item, i) => (
                    <li key={i}>{item.quantity} × {item.name}{item.options.length ? ` (${item.options.join(", ")})` : ""} — ₹{item.line_total}</li>
                  ))}
                </ul>
                <div className="mt-1 text-right">₹{o.total}</div>
              </li>
            ))}
          </ul>
        </StatusCard>
      )}
    </div>
  );
}
