import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { customerApi } from "../../services/customer";
import { errorMessage, errorCodeOf } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";
import { CustomerShell } from "./MenuPage";
import type { SessionOrder, SessionView } from "../../types/api";

const LABELS: Record<SessionOrder["status"], string> = {
  RECEIVED: "Received",
  PREPARING: "Being prepared",
  READY: "Ready",
  COMPLETED: "Completed",
  REJECTED: "Not accepted",
};

/**
 * Shows every order in this guest's session, each separately, with a running total.
 * It uses the session cookie only; no order token appears in the address.
 * Polling every 10 seconds until Phase 5 adds live updates.
 */
export default function SessionPage() {
  const { token = "" } = useParams();
  const [view, setView] = useState<SessionView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ended, setEnded] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const load = () =>
      customerApi
        .session(token)
        .then((data) => {
          if (!cancelled) setView(data);
        })
        .catch((err) => {
          if (cancelled) return;
          const code = errorCodeOf(err);
          if (code === "SESSION_EXPIRED" || code === "SESSION_CLOSED" || code === "SESSION_REQUIRED") {
            setEnded(true);
          } else {
            setError(errorMessage(err));
          }
        });
    load();
    const timer = window.setInterval(load, 10000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [token]);

  return (
    <CustomerShell right={<Link to={`/r/${token}/cart`} className="text-sm text-blue-700 underline">Order more</Link>}>
      <ErrorBanner message={error} />
      {ended && (
        <div className="rounded-lg border border-slate-200 bg-white p-5 text-sm">
          <p>Your table session is no longer active. Start a new one to order again.</p>
          <Link className="mt-3 inline-block text-blue-700 underline" to={`/r/${token}/cart`}>Start a new session</Link>
        </div>
      )}
      {!view && !ended && !error && <p className="text-slate-600">Loading your orders…</p>}
      {view && (
        <div className="space-y-4">
          <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm">
            <p className="font-medium">{view.mode === "dine_in" ? `Table ${view.table_number}` : "Self-service"}</p>
            <p className="text-slate-600">Running total ₹{view.running_total}</p>
          </div>
          {view.orders.length === 0 && <p className="text-sm text-slate-600">No orders yet.</p>}
          {view.orders.map((order) => (
            <div key={order.order_id} className="rounded-lg border border-slate-200 bg-white p-4 text-sm">
              <div className="mb-2 flex items-center justify-between">
                <span className="font-semibold">Order #{order.display_number}</span>
                <span className="text-slate-700">{LABELS[order.status]}</span>
              </div>
              <ul className="space-y-1">
                {order.items.map((item, index) => (
                  <li key={index} className="flex justify-between">
                    <span>
                      {item.quantity} × {item.name}
                      {item.options.length > 0 && <span className="text-slate-500"> ({item.options.join(", ")})</span>}
                    </span>
                    <span>₹{item.line_total}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-right font-medium">₹{order.total}</p>
            </div>
          ))}
        </div>
      )}
    </CustomerShell>
  );
}
