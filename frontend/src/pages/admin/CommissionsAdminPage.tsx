import { useEffect, useState } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, SuccessBanner, TextInput } from "../../components/Form";
import { adminCommissionApi, type SettlementRow } from "../../services/commissions";
import { errorMessage } from "../../services/errors";

interface Row {
  restaurant_id: string;
  name: string;
  status: string;
  completed_orders: number;
  commission_generated: string;
  commission_paid: string;
  outstanding: string;
}

/** Super Admin commission view (D-018 to D-021). Only the administrator changes payment status. */
export default function CommissionsAdminPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [pending, setPending] = useState<SettlementRow[]>([]);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function load() {
    try {
      setRows((await adminCommissionApi.platform()).restaurants as Row[]);
      setPending(await adminCommissionApi.pending());
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function act(action: () => Promise<unknown>, message: string) {
    setError(null);
    setNotice(null);
    try {
      await action();
      setNotice(message);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div className="max-w-5xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Commission and payments</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Weekly statements">
        <p className="mb-3 text-sm text-slate-600">Statements are issued automatically each week. You can also issue last week's now.</p>
        <Button onClick={() => act(() => adminCommissionApi.generate(), "Statements issued for last week.")}>Issue last week's statements</Button>
      </StatusCard>

      <StatusCard title="Payment references waiting to be checked">
        {pending.length === 0 && <p className="text-sm text-slate-600">Nothing waiting.</p>}
        <ul className="space-y-4 text-sm">
          {pending.map((p) => (
            <li key={p.id} className="rounded-md border border-slate-200 p-3">
              <div className="font-medium">{p.restaurant_name} · ₹{p.amount} · {p.period}</div>
              <div>UPI reference: <strong>{p.reference}</strong></div>
              <div className="mt-2 flex flex-wrap items-end gap-2">
                <TextInput
                  placeholder="Note (required to reject)"
                  value={notes[p.id] ?? ""}
                  onChange={(e) => setNotes({ ...notes, [p.id]: e.target.value })}
                />
                <Button onClick={() => act(() => adminCommissionApi.verify(p.id, notes[p.id] ?? ""), "Payment verified. Statement marked paid.")}>
                  Verified in bank
                </Button>
                <Button variant="danger" disabled={!(notes[p.id] ?? "").trim()} onClick={() => act(() => adminCommissionApi.reject(p.id, notes[p.id] ?? ""), "Payment rejected.")}>
                  Not found
                </Button>
              </div>
            </li>
          ))}
        </ul>
      </StatusCard>

      <StatusCard title="Restaurants">
        <table className="w-full text-left text-sm">
          <thead className="text-slate-500">
            <tr><th className="py-1">Restaurant</th><th>Completed</th><th>Generated</th><th>Paid</th><th>Outstanding</th><th /></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.restaurant_id} className="border-t border-slate-200">
                <td className="py-2">{r.name} <span className="text-xs text-slate-500">({r.status.toLowerCase()})</span></td>
                <td>{r.completed_orders}</td>
                <td>₹{r.commission_generated}</td>
                <td>₹{r.commission_paid}</td>
                <td>₹{r.outstanding}</td>
                <td className="space-x-2">
                  {r.status === "ACTIVE" && (
                    <Button variant="ghost" className="px-2 py-1 text-xs" onClick={() => {
                      const reason = window.prompt("Reason for restricting (e.g. statement unpaid after grace period):");
                      if (reason?.trim()) act(() => adminCommissionApi.restrict(r.restaurant_id, reason.trim()), "Restaurant restricted. New orders are stopped.");
                    }}>Restrict</Button>
                  )}
                  {r.status === "RESTRICTED" && (
                    <Button variant="ghost" className="px-2 py-1 text-xs" onClick={() => {
                      const reason = window.prompt("Reason for reactivating (e.g. payment verified):");
                      if (reason?.trim()) act(() => adminCommissionApi.reactivate(r.restaurant_id, reason.trim()), "Restaurant reactivated.");
                    }}>Reactivate</Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </StatusCard>
    </div>
  );
}
