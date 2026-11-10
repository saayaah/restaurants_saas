import { useEffect, useState } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea } from "../../components/Form";
import { adminApi } from "../../services/admin";
import { errorMessage } from "../../services/errors";
import type { AdminSupportItem } from "../../types/api";

export default function SupportRequestsPage() {
  const [items, setItems] = useState<AdminSupportItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function load() {
    try {
      setItems(await adminApi.supportRequests());
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Reconsideration requests</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />
      {items.length === 0 && !error && <p className="text-sm text-slate-600">No open requests.</p>}
      {items.map((item) => (
        <Decision
          key={item.id}
          item={item}
          onDone={async (message) => {
            setNotice(message);
            await load();
          }}
          onError={setError}
        />
      ))}
    </div>
  );
}

function Decision({
  item,
  onDone,
  onError,
}: {
  item: AdminSupportItem;
  onDone: (message: string) => Promise<void>;
  onError: (message: string | null) => void;
}) {
  const [reason, setReason] = useState("");
  const [toStatus, setToStatus] = useState<"PENDING_APPROVAL" | "ACTIVE">("PENDING_APPROVAL");
  const [busy, setBusy] = useState(false);

  async function submit(decision: "APPROVE" | "REJECT", event: { preventDefault: () => void }) {
    event.preventDefault();
    setBusy(true);
    onError(null);
    try {
      await adminApi.decideReconsideration(item.id, decision, reason.trim(), decision === "APPROVE" ? toStatus : undefined);
      await onDone(decision === "APPROVE" ? "Reconsideration approved." : "Reconsideration rejected.");
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <StatusCard title={`${item.restaurant_name} (currently ${item.restaurant_status.replace("_", " ").toLowerCase()})`}>
      <div className="space-y-4">
        <p className="font-medium">{item.subject}</p>
        <p className="whitespace-pre-line text-sm text-slate-700">{item.body}</p>
        <form className="space-y-3">
          <Field label="Decision reason (required)">
            <TextArea rows={3} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} required />
          </Field>
          <Field label="If approving, restaurant status">
            <select
              className="rounded-md border border-slate-300 bg-white px-3 py-2"
              value={toStatus}
              onChange={(e) => setToStatus(e.target.value as "PENDING_APPROVAL" | "ACTIVE")}
            >
              <option value="PENDING_APPROVAL">Back to review (pending approval)</option>
              <option value="ACTIVE">Active now</option>
            </select>
          </Field>
          <div className="flex gap-2">
            <Button type="button" disabled={busy || !reason.trim()} onClick={(e) => submit("APPROVE", e)}>Approve</Button>
            <Button type="button" variant="danger" disabled={busy || !reason.trim()} onClick={(e) => submit("REJECT", e)}>
              Reject
            </Button>
          </div>
        </form>
      </div>
    </StatusCard>
  );
}
