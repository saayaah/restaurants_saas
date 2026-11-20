import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { customerApi } from "../../services/customer";
import { errorMessage, errorCodeOf } from "../../services/errors";
import { Button, ErrorBanner } from "../../components/Form";
import { CustomerShell, lookFromBranding, type BrandLook } from "./MenuPage";
import type { SessionOrder, SessionView } from "../../types/api";

const STATUS: Record<SessionOrder["status"], { label: string; served: boolean }> = {
  RECEIVED: { label: "Received", served: false },
  PREPARING: { label: "Preparing", served: false },
  READY: { label: "Ready", served: false },
  COMPLETED: { label: "Served", served: true },
  REJECTED: { label: "Not accepted", served: false },
};

function whenLabel(iso: string): string {
  const created = new Date(iso);
  const now = new Date();
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  const time = created.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  if (created.toDateString() === now.toDateString()) return `Today, ${time}`;
  if (created.toDateString() === yesterday.toDateString()) return `Yesterday, ${time}`;
  return `${created.toLocaleDateString([], { day: "numeric", month: "short" })}, ${time}`;
}

/**
 * The guest's orders for this table visit, with the bill, bill request and the way to track or add orders.
 * It uses the session cookie only; no order token appears in the address.
 * Polling every 10 seconds until live updates are added.
 */
export default function SessionPage() {
  const { token = "" } = useParams();
  const [searchParams] = useSearchParams();
  const [view, setView] = useState<SessionView | null>(null);
  const [look, setLook] = useState<BrandLook | undefined>(undefined);
  const [closedBillId, setClosedBillId] = useState<string | null>(null);
  // Opened by View bill (or ?bill=1 from the Track page). The bill also opens on its own when it is first issued.
  const [billOpen, setBillOpen] = useState(searchParams.get("bill") === "1");
  const [error, setError] = useState<string | null>(null);
  const [ended, setEnded] = useState(false);
  const showBill = Boolean(view && view.bill && (billOpen || (view.bill.status === "ISSUED" && view.bill.id !== closedBillId)));

  useEffect(() => {
    customerApi.menu(token).then((m) => setLook(lookFromBranding(m.restaurant.branding))).catch(() => undefined);
  }, [token]);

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

  async function requestBill() {
    setError(null);
    try {
      setView(await customerApi.requestBill(token));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const primary = look?.primary ?? "#287653";
  const orders = view ? view.orders : [];
  const live = orders.filter((o) => o.status !== "REJECTED");
  const canRequestBill = Boolean(
    view && view.bill_request_enabled && !view.bill && view.bill_request_status === null &&
      live.length > 0 && live.every((o) => o.status === "READY" || o.status === "COMPLETED"),
  );

  return (
    <CustomerShell look={look} right={null}>
      <div className="mx-auto max-w-md">
        <div className="flex items-center justify-between py-2">
          <span aria-hidden="true" className="flex h-10 w-10 items-center justify-center text-[#252B29]">
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M3 12a9 9 0 1 0 3-6.7" />
              <path d="M3 4v4h4M12 7v5l3 2" />
            </svg>
          </span>
          <h1 className="text-lg font-semibold text-[#252B29]">My Orders</h1>
          <span aria-hidden="true" className="w-10" />
        </div>

        <ErrorBanner message={error} />

        {ended && (
          <div className="mt-4 rounded-2xl bg-white p-5 text-sm text-[#252B29] shadow-sm">
            <p>Your table session is no longer active. Start a new one to order again.</p>
            <Link className="mt-3 inline-block font-medium text-[#287653] underline" to={`/r/${token}/cart`}>Start a new session</Link>
          </div>
        )}

        {!view && !ended && !error && <p className="mt-10 text-center text-sm text-[#5F6663]">Loading your orders…</p>}

        {view && (
          <>
            {(view.bill || view.bill_request_status) && (
              <div className="mt-4 space-y-2 rounded-2xl bg-white p-4 text-sm text-[#252B29] shadow-sm">
                {view.bill && (
                  <p className="font-medium">
                    Your bill: ₹{view.bill.total} · balance ₹{view.bill.balance}
                    {view.bill.status === "PAID" ? " · paid, thank you" : ""}
                  </p>
                )}
                {view.bill_request_status && (
                  <p className="text-[#5F6663]">
                    {view.orders.some((o) => o.status !== "COMPLETED" && o.status !== "REJECTED")
                      ? "Your food is still being prepared. Your bill will appear here when everything is served."
                      : "Your bill is being prepared."}
                  </p>
                )}
              </div>
            )}

            <div className="mt-4 space-y-3">
              {view.orders.length === 0 && <p className="text-sm text-[#5F6663]">No orders yet.</p>}
              {orders.map((order) => (
                <div key={order.order_id} className="flex items-center gap-3 rounded-2xl bg-white p-3 shadow-sm">
                  <span aria-hidden="true" className="h-20 w-20 flex-none rounded-xl bg-[#E8F2EC]" />
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold text-[#252B29]">
                      {order.items.map((i) => `${i.quantity} × ${i.name}`).join(", ") || "Order"}
                    </span>
                    <span className="mt-1 block font-semibold text-[#252B29]">₹{order.total}</span>
                  </span>
                  <span className="flex flex-none flex-col items-end gap-2">
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-semibold ${
                        STATUS[order.status].served ? "bg-[#E8F2EC] text-[#287653]" : "bg-[#F5F6F5] text-[#252B29]"
                      }`}
                    >
                      {STATUS[order.status].label}
                    </span>
                    <span className="text-xs text-[#5F6663]">{whenLabel(order.created_at)}</span>
                  </span>
                  <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 flex-none text-[#858B87]" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M9 6l6 6-6 6" />
                  </svg>
                </div>
              ))}
            </div>

            <div className="mt-6 space-y-3">
              <Link to={`/r/${token}/menu`} className="block w-full rounded-full py-4 text-center font-semibold text-white" style={{ background: primary }}>
                Order More
              </Link>
              <Link
                to={`/r/${token}/track`}
                className="block w-full rounded-full border-2 py-4 text-center font-semibold"
                style={{ borderColor: primary, color: primary }}
              >
                Track your order
              </Link>
              {canRequestBill && (
                <Button className="w-full" onClick={() => requestBill()}>
                  Request bill
                </Button>
              )}
              {view.bill && (
                <Button className="w-full" onClick={() => setBillOpen(true)}>
                  View bill
                </Button>
              )}
            </div>
          </>
        )}
      </div>

      {showBill && view && view.bill && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 text-[#252B29] shadow-xl">
            <h2 className="text-lg font-semibold">Your bill</h2>
            <ul className="mt-3 space-y-1 text-sm">
              {view.orders
                .filter((o) => o.status !== "REJECTED")
                .flatMap((o) => o.items)
                .map((item, i) => (
                  <li key={i}>
                    {item.quantity} × {item.name}
                  </li>
                ))}
            </ul>
            <div className="mt-4 flex justify-between font-semibold">
              <span>Total</span>
              <span>₹{view.bill.total}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>Paid</span>
              <span>₹{view.bill.paid}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>To pay</span>
              <span>₹{view.bill.balance}</span>
            </div>
            <p className="mt-4 text-sm text-[#5F6663]">Please pay at the counter. Show this screen to the staff.</p>
            <button
              type="button"
              className="mt-4 w-full rounded-full py-3 font-semibold text-white"
              style={{ background: primary }}
              onClick={() => { setClosedBillId(view.bill!.id); setBillOpen(false); }}
            >
              Close
            </button>
          </div>
        </div>
      )}
    </CustomerShell>
  );
}
