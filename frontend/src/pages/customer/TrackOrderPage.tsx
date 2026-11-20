import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "../../components/Form";
import { customerApi } from "../../services/customer";
import { CustomerShell, lookFromBranding, type BrandLook } from "./MenuPage";
import type { SessionOrder, SessionView } from "../../types/api";

// The four steps shown to the guest.
const STEPS = ["Order placed", "Preparing your food", "Ready to serve"];

// 0 = placed, 1 = preparing, 2 = ready, 3 = served.
function stageOf(order: SessionOrder): number {
  if (order.status === "COMPLETED" || order.status === "READY") return 2;
  if (order.status === "PREPARING") return 1;
  return 0;
}

function timeOf(iso: string): string {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

const HEADINGS = [
  "Your order has been sent",
  "Your food is being prepared",
  "Your food is ready!",
];

export default function TrackOrderPage() {
  const { token = "" } = useParams();
  const [session, setSession] = useState<SessionView | null>(null);
  const [checked, setChecked] = useState(false);
  const [look, setLook] = useState<BrandLook | undefined>(undefined);

  useEffect(() => {
    customerApi
      .menu(token)
      .then((menu) => setLook(lookFromBranding(menu.restaurant.branding)))
      .catch(() => undefined);
  }, [token]);

  // Refresh every 10 seconds, so the steps move on without a reload.
  useEffect(() => {
    let alive = true;
    const load = () =>
      customerApi
        .session(token)
        .then((view) => {
          if (alive) setSession(view);
        })
        .catch(() => {
          if (alive) setSession(null);
        })
        .finally(() => {
          if (alive) setChecked(true);
        });
    load();
    const timer = window.setInterval(load, 10000);
    return () => {
      alive = false;
      window.clearInterval(timer);
    };
  }, [token]);

  const primary = look?.primary ?? "#287653";
  const live = (session?.orders ?? []).filter((o) => o.status !== "REJECTED");
  const current = [...live].reverse().find((o) => o.status !== "COMPLETED") ?? live[live.length - 1];
  const others = live.filter((o) => o !== current);
  const stage = current ? stageOf(current) : 0;
  const canRequestBill = Boolean(
    session && session.bill_request_enabled && !session.bill && session.bill_request_status === null &&
      live.length > 0 && live.every((o) => o.status === "READY" || o.status === "COMPLETED"),
  );

  async function requestBill() {
    try {
      setSession(await customerApi.requestBill(token));
    } catch {
      // The orders page shows the reason if the request is refused.
    }
  }

  return (
    <CustomerShell look={look} right={null}>
      <div className="mx-auto max-w-md">
        <div className="flex items-center justify-between py-2">
          <Link to={`/r/${token}`} aria-label="Back to menu" className="flex h-10 w-10 items-center justify-center text-[#252B29]">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" /></svg>
          </Link>
          <h1 className="text-lg font-semibold text-[#252B29]">Track your order</h1>
          <span aria-hidden="true" className="w-10" />
        </div>

        {!checked && <p className="mt-10 text-center text-sm text-[#5F6663]">Loading your order…</p>}

        {checked && !current && (
          <div className="mt-6 space-y-4 rounded-2xl bg-white p-6 text-center shadow-sm">
            <p className="text-sm text-[#5F6663]">You have not placed an order yet.</p>
            <Link to={`/r/${token}/menu`} className="block w-full rounded-full py-4 font-semibold text-white" style={{ background: primary }}>
              Order now
            </Link>
          </div>
        )}

        {checked && current && (
          <div className="mt-4 space-y-6 rounded-2xl bg-white p-6 shadow-sm">
            <div className="text-center">
              <h2 className="mt-1 text-xl font-semibold text-[#252B29]">{HEADINGS[stage]}</h2>
              <p className="mt-1 text-sm text-[#5F6663]">
                {stage === 2 ? "Enjoy your meal. Thank you for dining with us." : "Delicious food is on its way to your table."}
              </p>
            </div>

            <ol className="space-y-0">
              {STEPS.map((label, index) => {
                const done = index <= stage;
                const isCurrent = index === stage;
                const last = index === STEPS.length - 1;
                return (
                  <li key={label} className="relative flex gap-4 pb-6 last:pb-0">
                    {!last && (
                      <span
                        aria-hidden="true"
                        className="absolute left-[11px] top-6 h-full w-0.5"
                        style={{ background: index < stage ? primary : "#E8EBE9" }}
                      />
                    )}
                    <span
                      className="relative z-10 flex h-6 w-6 flex-none items-center justify-center rounded-full border-2"
                      style={{ borderColor: done ? primary : "#E8EBE9", background: done && !isCurrent ? primary : "#FFFFFF" }}
                    >
                      {done && !isCurrent && (
                        <svg aria-hidden="true" viewBox="0 0 24 24" className="h-3.5 w-3.5 text-white" fill="none" stroke="currentColor" strokeWidth="3"><path d="M5 12l5 5 9-10" /></svg>
                      )}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className={`block text-sm ${done ? "font-semibold text-[#252B29]" : "text-[#858B87]"}`}>{label}</span>
                      {index === 0 && <span className="block text-xs text-[#5F6663]">{timeOf(current.created_at)}</span>}
                    </span>
                  </li>
                );
              })}
            </ol>

            {others.length > 0 && (
              <div className="border-t border-[#E8EBE9] pt-4">
                <p className="mb-2 text-sm font-semibold text-[#252B29]">Your other orders</p>
                <ul className="space-y-2 text-sm text-[#252B29]">
                  {others.map((o) => (
                    <li key={o.order_id} className="flex justify-between">
                      <span className="min-w-0 truncate pr-3">{o.items.map((i) => `${i.quantity} × ${i.name}`).join(", ") || "Order"}</span>
                      <span className="text-[#5F6663]">{STEPS[stageOf(o)]}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <Link to={`/r/${token}/menu`} className="block w-full rounded-full py-4 text-center font-semibold text-white" style={{ background: primary }}>
              Order more
            </Link>
            <Link to={`/r/${token}/session`} className="block w-full rounded-full border-2 py-4 text-center font-semibold" style={{ borderColor: primary, color: primary }}>
              See all your orders
            </Link>
            {canRequestBill && (
              <Button className="w-full" onClick={() => requestBill()}>
                Request bill
              </Button>
            )}
            {session?.bill && (
              <Link to={`/r/${token}/session?bill=1`} className="block w-full rounded-full border-2 py-4 text-center font-semibold" style={{ borderColor: primary, color: primary }}>
                View bill
              </Link>
            )}
          </div>
        )}
      </div>
    </CustomerShell>
  );
}
