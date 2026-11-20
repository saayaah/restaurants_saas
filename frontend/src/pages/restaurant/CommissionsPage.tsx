import { useEffect, useState } from "react";
import { toDataURL } from "qrcode";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { ownerCommissionApi, type CommissionStats, type Statement } from "../../services/commissions";
import { errorMessage } from "../../services/errors";

/**
 * Commission statements for the owner. Pay the platform by UPI QR code, then enter the UPI reference.
 * No money passes through this software.
 */
export default function CommissionsPage() {
  const [stats, setStats] = useState<CommissionStats | null>(null);
  const [statements, setStatements] = useState<Statement[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function load() {
    try {
      const data = await ownerCommissionApi.summary();
      setStats(data.stats);
      setStatements(data.statements);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Platform commission</h1>
      <p className="text-sm text-slate-600">
        ₹1 for each table session, charged once when the session's first order is completed. Pay the platform by UPI from your own app, then enter the transaction reference here.
      </p>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      {stats && (
        <StatusCard title="Summary">
          <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
            <div><dt className="text-slate-500">Completed orders</dt><dd className="text-lg font-semibold">{stats.completed_orders}</dd></div>
            <div><dt className="text-slate-500">Table sessions charged</dt><dd className="text-lg font-semibold">{stats.eligible_commission_orders}</dd></div>
            <div><dt className="text-slate-500">Commission so far</dt><dd className="text-lg font-semibold">₹{stats.commission_generated}</dd></div>
            <div><dt className="text-slate-500">Outstanding</dt><dd className="text-lg font-semibold">₹{stats.outstanding}</dd></div>
          </dl>
        </StatusCard>
      )}

      {statements.length === 0 && <p className="text-sm text-slate-600">No statements yet. A statement is issued each Monday for the previous week.</p>}
      {statements.map((s) => (
        <StatementCard key={s.id} statement={s} onDone={async (message) => { setNotice(message); await load(); }} onError={setError} />
      ))}
    </div>
  );
}

function StatementCard({
  statement,
  onDone,
  onError,
}: {
  statement: Statement;
  onDone: (message: string) => Promise<void>;
  onError: (message: string | null) => void;
}) {
  const [qr, setQr] = useState<string | null>(null);
  const [reference, setReference] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (statement.upi_qr_data && statement.status === "OPEN") {
      toDataURL(statement.upi_qr_data, { width: 240, margin: 1 }).then(setQr).catch(() => setQr(null));
    }
  }, [statement]);

  const pending = statement.payments.some((p) => p.status === "SUBMITTED");

  async function submit() {
    setBusy(true);
    onError(null);
    try {
      await ownerCommissionApi.submitReference(statement.id, reference.trim());
      setReference("");
      await onDone("Reference sent. The platform will check it against the bank.");
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <StatusCard title={`${statement.period_start} to ${statement.period_end} · ${statement.order_count} order(s) · ₹${statement.amount}`}>
      <div className="space-y-4 text-sm">
        <p>
          Status: <strong>{statement.status === "PAID" ? "Paid" : "Unpaid"}</strong>
          {statement.status === "OPEN" && ` · due ${new Date(statement.due_at).toLocaleDateString()}`}
          {statement.overdue && <span className="ml-2 font-semibold text-red-700">Overdue: pay now to keep taking orders</span>}
        </p>

        {statement.status === "OPEN" && qr && (
          <div className="flex flex-wrap items-center gap-4">
            <img src={qr} alt="UPI payment QR code" className="h-48 w-48" />
            <div className="space-y-3">
              <p className="text-slate-600">Scan with any UPI app and pay exactly ₹{statement.amount}.</p>
              {!pending ? (
                <div className="flex items-end gap-2">
                  <Field label="UPI transaction reference">
                    <TextInput value={reference} onChange={(e) => setReference(e.target.value)} maxLength={30} />
                  </Field>
                  <Button disabled={busy || reference.trim().length < 6} onClick={submit}>Send reference</Button>
                </div>
              ) : (
                <p className="text-slate-700">A reference is waiting to be checked.</p>
              )}
            </div>
          </div>
        )}
        {statement.status === "OPEN" && !qr && (
          <p className="text-slate-600">The payment QR is not available yet. Please contact the platform.</p>
        )}

        {statement.payments.length > 0 && (
          <ul className="space-y-1 text-slate-700">
            {statement.payments.map((p) => (
              <li key={p.reference}>
                Reference {p.reference}: {p.status.toLowerCase()}{p.note ? ` (${p.note})` : ""}
              </li>
            ))}
          </ul>
        )}
      </div>
    </StatusCard>
  );
}
