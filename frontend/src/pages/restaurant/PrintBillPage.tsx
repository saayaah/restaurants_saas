import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { ownerApi } from "../../services/owner";
import { errorMessage } from "../../services/errors";
import type { BillView, SessionOrder } from "../../types/api";

interface Detail {
  id: string;
  table_number: string | null;
  orders: SessionOrder[];
  bill: BillView | null;
  restaurant_name?: string;
}

/** A printable bill for one table session. Opens in its own tab from the Guest sessions page. */
export default function PrintBillPage() {
  const { id = "" } = useParams();
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    ownerApi.sessionDetail(id).then((d) => setDetail(d as unknown as Detail)).catch((err) => setError(errorMessage(err)));
  }, [id]);

  if (error) return <p className="p-6 text-red-700">{error}</p>;
  if (!detail) return <p className="p-6 text-slate-600">Preparing the bill…</p>;

  return (
    <div className="mx-auto max-w-md bg-white p-6 text-sm text-slate-900">
      <style>{"@media print { nav, aside, header, .print\\:hidden { display: none !important; } body { background: white; } }"}</style>
      <div className="mb-4 flex justify-end print:hidden">
        <button type="button" className="rounded-md bg-slate-900 px-4 py-2 text-white" onClick={() => window.print()}>Print bill</button>
      </div>
      <div className="text-center">
        <h1 className="text-lg font-semibold">{detail.restaurant_name ?? "Restaurant bill"}</h1>
        <p className="text-slate-600">{detail.table_number ? `Table ${detail.table_number}` : "Bill"}</p>
        <p className="text-xs text-slate-500">{new Date().toLocaleString()}</p>
      </div>
      <hr className="my-4 border-dashed" />
      {detail.orders.map((o) =>
        o.status === "REJECTED" ? null : (
          <div key={o.order_id} className="mb-2">
            <div className="text-xs text-slate-500">Order #{o.display_number}</div>
            {o.items.map((item, i) => (
              <div key={i} className="flex justify-between">
                <span>{item.quantity} × {item.name}</span>
                <span>₹{item.line_total}</span>
              </div>
            ))}
          </div>
        ),
      )}
      <hr className="my-4 border-dashed" />
      {detail.bill ? (
        <div className="space-y-1">
          <div className="flex justify-between font-semibold"><span>Total</span><span>₹{detail.bill.total}</span></div>
          {detail.bill.payments.map((p, i) => (
            <div key={i} className="flex justify-between text-slate-600">
              <span>Paid ({p.method.toLowerCase().replace("_", " ")})</span>
              <span>₹{p.amount}</span>
            </div>
          ))}
          <div className="flex justify-between"><span>Balance</span><span>₹{detail.bill.balance}</span></div>
          <p className="pt-2 text-center text-xs text-slate-500">{detail.bill.status === "PAID" ? "Paid. Thank you!" : "Please pay at the counter."}</p>
        </div>
      ) : (
        <p className="text-center text-slate-600">No bill has been issued for this session yet.</p>
      )}
    </div>
  );
}
