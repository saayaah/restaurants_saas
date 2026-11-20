import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import StatusCard from "./StatusCard";
import { kitchenApi, type KitchenOrder } from "../services/kitchen";
import { ownerApi, billingApi } from "../services/owner";
import type { OwnerSessionSummary } from "../types/api";

/** Live numbers for the owner's day, refreshed every 20 seconds. Read-only. */
export default function OwnerStats() {
  const [orders, setOrders] = useState<KitchenOrder[]>([]);
  const [sessions, setSessions] = useState<OwnerSessionSummary[]>([]);
  const [requests, setRequests] = useState<{ id: string }[]>([]);

  useEffect(() => {
    let cancelled = false;
    const load = () =>
      Promise.all([kitchenApi.orders(), ownerApi.sessions("ACTIVE"), billingApi.billRequests()])
        .then(([o, s, r]) => {
          if (cancelled) return;
          setOrders(o);
          setSessions(s);
          setRequests(r);
        })
        .catch(() => undefined);
    load();
    const timer = window.setInterval(load, 20000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const count = (status: KitchenOrder["status"]) => orders.filter((o) => o.status === status).length;
  const runningTotal = sessions.reduce((sum, s) => sum + Number(s.running_total), 0);

  const tiles = [
    { label: "New orders", value: count("RECEIVED"), to: "/kitchen" },
    { label: "Being prepared", value: count("PREPARING"), to: "/kitchen" },
    { label: "Ready to serve", value: count("READY"), to: "/kitchen" },
    { label: "Guests seated", value: sessions.length, to: "/owner/sessions" },
    { label: "Running total", value: `₹${runningTotal.toFixed(2)}`, to: "/owner/sessions" },
    { label: "Bill requests", value: requests.length, to: "/owner/sessions" },
  ];

  return (
    <StatusCard title="Today at a glance">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {tiles.map((t) => (
          <Link key={t.label} to={t.to} className="rounded-md border border-slate-200 p-3 hover:bg-slate-50">
            <div className="text-2xl font-semibold text-slate-900">{t.value}</div>
            <div className="text-xs text-slate-600">{t.label}</div>
          </Link>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-3 text-sm">
        <Link className="text-blue-700 underline" to="/kitchen">Open kitchen screen</Link>
        <Link className="text-blue-700 underline" to="/owner/menu">Edit menu</Link>
        <Link className="text-blue-700 underline" to="/owner/tables">Tables and QR</Link>
        <Link className="text-blue-700 underline" to="/owner/commission">Commission</Link>
      </div>
    </StatusCard>
  );
}
