import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";
import type { BillView, SessionOrder } from "../../types/api";

interface SessionDetail {
  id: string;
  table_number: string | null;
  opened_at: string;
  orders: SessionOrder[];
  bill: BillView | null;
}

/** A printable bill for one table session: the orders, the total, the payments and the balance. */
export default function BillPrintPage() {
  const { id = "" } = useParams();
  const [detail, setDetail] = useState<SessionDetail | null>(null);
  const [restaurantName, setRestaurantName] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([ownerApi.sessionDetail(id), ownerApi.profile()])
      .then(([session, profile]) => {
        setDetail(session as SessionDetail);
        setRestaurantName(profile.name);
      })
      .catch((err) => setError(errorMessage(err)));
  }, [id]);

  if (error) return <div className="p-6"><ErrorBanner message={error} /></div>;
  if (!detail) return <p className="p-6 text-slate-600">Loading bill…</p>;

  const billed = detail.orders.filter((o) => o.status !== "REJECTED");

  return (
    <div className="mx-auto max-w-xl space-y-6 bg-white p-6 text-sm text-slate-900 print:max-w-none print:p-0">
      <div className="flex items-center justify-between print:hidden">
        <Link className="text-blue-700 underline" to="/owner/sessions">Back to guest sessions</Link>
        <button type="button" className="rounded-md bg-slate-900 px-4 py-2 text-white" onClick={() => window.print()}>
          Print bill
        </button>
      </div>

      {!detail.bill ? (
        <p className="rounded-md bg-amber-50 p-3 text-amber-900 print:hidden">
          No bill has been issued for this session yet. Issue the bill first, then print it.
        </p>
      ) : (
        <article className="space-y-4">
          <header className="space-y-1 border-b border-slate-300 pb-3 text-center">
            <h1 className="text-xl font-bold">{restaurantName}</h1>
            <p>Table {detail.table_number ?? "—"}</p>
            <p className="text-xs text-slate-600">
              Bill {detail.bill.id.slice(0, 8).toUpperCase()} · {new Date(detail.bill.issued_at).toLocaleString()}
            </p>
          </header>

          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-300 text-left">
                <th className="py-1">Item</th>
                <th className="py-1 text-center">Qty</th>
                <th className="py-1 text-right">Amount</th>
              </tr>
            </thead>
            <tbody>
              {billed.flatMap((order) =>
                order.items.map((item, i) => (
                  <tr key={`${order.order_id}-${i}`} className="border-b border-slate-100">
                    <td className="py-1">
                      {item.name}
                      {item.options.length > 0 && <span className="text-xs text-slate-600"> ({item.options.join(", ")})</span>}
                    </td>
                    <td className="py-1 text-center">{item.quantity}</td>
                    <td className="py-1 text-right">₹{item.line_total}</td>
                  </tr>
                )),
              )}
            </tbody>
          </table>

          <dl className="space-y-1 border-t border-slate-300 pt-3">
            <div className="flex justify-between font-semibold"><dt>Total</dt><dd>₹{detail.bill.total}</dd></div>
            {detail.bill.payments.map((p, i) => (
              <div key={i} className="flex justify-between text-slate-700">
                <dt>Paid · {p.method.replace("_", " ").toLowerCase()}</dt>
                <dd>₹{p.amount}</dd>
              </div>
            ))}
            <div className="flex justify-between font-semibold"><dt>Balance</dt><dd>₹{detail.bill.balance}</dd></div>
          </dl>

          <p className="pt-4 text-center text-xs text-slate-600">
            {detail.bill.status === "PAID" ? "Paid. Thank you for dining with us." : "Please pay at the counter. Thank you."}
          </p>
        </article>
      )}
    </div>
  );
}
