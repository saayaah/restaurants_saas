import { useEffect, useState } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, TextInput } from "../../components/Form";
import { historyApi, type OrderHistory } from "../../services/history";
import { errorMessage } from "../../services/errors";

function today(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** One day's orders with totals. The day report can be printed. */
export default function OrderHistoryPage() {
  const [date, setDate] = useState(today());
  const [data, setData] = useState<OrderHistory | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load(day: string) {
    setError(null);
    try {
      setData(await historyApi.day(day));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load(date);
  }, []);

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">Order history</h1>
        <div className="flex items-end gap-2 print:hidden">
          <Field label="Day">
            <TextInput type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </Field>
          <Button onClick={() => load(date)}>Show</Button>
          <Button variant="ghost" onClick={() => window.print()} disabled={!data}>Print day report</Button>
        </div>
      </div>
      <ErrorBanner message={error} />

      {data && (
        <>
          <StatusCard title={`Summary for ${data.date}`}>
            <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-5">
              <div><dt className="text-slate-500">Orders</dt><dd className="text-lg font-semibold">{data.summary.orders}</dd></div>
              <div><dt className="text-slate-500">Completed</dt><dd className="text-lg font-semibold">{data.summary.completed}</dd></div>
              <div><dt className="text-slate-500">Rejected</dt><dd className="text-lg font-semibold">{data.summary.rejected}</dd></div>
              <div><dt className="text-slate-500">In progress</dt><dd className="text-lg font-semibold">{data.summary.in_progress}</dd></div>
              <div><dt className="text-slate-500">Revenue</dt><dd className="text-lg font-semibold">₹{data.summary.revenue}</dd></div>
            </dl>
          </StatusCard>

          <StatusCard title="Orders">
            {data.orders.length === 0 ? (
              <p className="text-sm text-slate-600">No orders on this day.</p>
            ) : (
              <ul className="divide-y divide-slate-200 text-sm">
                {data.orders.map((o) => (
                  <li key={o.display_number} className="space-y-1 py-3">
                    <div className="flex flex-wrap justify-between gap-2">
                      <span>
                        <strong>#{o.display_number}</strong> · {o.table_number ? `Table ${o.table_number}` : "No table"} ·{" "}
                        {new Date(o.time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                      </span>
                      <span>{o.status.toLowerCase()} · ₹{o.total}</span>
                    </div>
                    <div className="text-slate-600">
                      {o.items.map((i) => `${i.quantity} × ${i.name}`).join(", ")}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </StatusCard>
        </>
      )}
    </div>
  );
}
