import { useState } from "react";
import { useAuth } from "../../app/AuthContext";
import { useKitchenFeed } from "../../app/useKitchenFeed";
import { kitchenApi, type KitchenOrder, type KitchenStatus } from "../../services/kitchen";
import { errorMessage } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";

const COLUMNS: { status: KitchenStatus; title: string }[] = [
  { status: "RECEIVED", title: "New" },
  { status: "PREPARING", title: "Preparing" },
  { status: "READY", title: "Ready" },
];

export default function KitchenPage() {
  const { me } = useAuth();
  const isOwner = me?.memberships.some((m) => m.role === "OWNER") ?? false;
  const { orders, link, setOrders } = useKitchenFeed();
  const [error, setError] = useState<string | null>(null);

  async function move(order: KitchenOrder, to: KitchenStatus) {
    setError(null);
    try {
      await kitchenApi.setStatus(order.order_id, to);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function reject(order: KitchenOrder) {
    const reason = window.prompt("Why is this order being rejected? (the guest will not be charged)");
    if (!reason || !reason.trim()) return;
    setError(null);
    try {
      await kitchenApi.setStatus(order.order_id, "REJECTED", reason.trim());
      setOrders((current) => current.filter((o) => o.order_id !== order.order_id));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-slate-300">
          {link === "live" ? "Live" : link === "connecting" ? "Connecting…" : "Offline: refreshing every 15 seconds"}
        </span>
      </div>
      <ErrorBanner message={error} />
      <div className="grid gap-4 md:grid-cols-3">
        {COLUMNS.map((column) => (
          <section key={column.status} className="rounded-lg bg-slate-800 p-3">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-300">
              {column.title} ({orders.filter((o) => o.status === column.status).length})
            </h2>
            <div className="space-y-3">
              {orders.filter((o) => o.status === column.status).map((order) => (
                <article key={order.order_id} className="rounded-md bg-white p-3 text-slate-900">
                  <div className="flex justify-between text-lg font-bold">
                    <span>#{order.display_number}</span>
                    <span>{order.table_number ? `Table ${order.table_number}` : "Counter"}</span>
                  </div>
                  <ul className="mt-2 space-y-1 text-base">
                    {order.items.map((item, index) => (
                      <li key={index}>
                        {item.quantity} × {item.name}
                        {item.options.length > 0 && <span className="text-slate-600"> ({item.options.join(", ")})</span>}
                        {item.notes && <div className="text-sm text-red-700">Note: {item.notes}</div>}
                      </li>
                    ))}
                  </ul>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {column.status === "RECEIVED" && (
                      <button type="button" className="rounded-md bg-slate-900 px-3 py-2 text-sm text-white" onClick={() => move(order, "PREPARING")}>
                        Start preparing
                      </button>
                    )}
                    {column.status === "RECEIVED" && isOwner && (
                      <button type="button" className="rounded-md border border-red-300 px-3 py-2 text-sm text-red-700" onClick={() => reject(order)}>
                        Reject
                      </button>
                    )}
                    {column.status === "PREPARING" && (
                      <button type="button" className="rounded-md bg-slate-900 px-3 py-2 text-sm text-white" onClick={() => move(order, "READY")}>
                        Finished preparing
                      </button>
                    )}
                    {column.status === "READY" && isOwner && (
                      <button type="button" className="rounded-md bg-green-700 px-3 py-2 text-sm text-white" onClick={() => move(order, "COMPLETED")}>
                        Completed
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
