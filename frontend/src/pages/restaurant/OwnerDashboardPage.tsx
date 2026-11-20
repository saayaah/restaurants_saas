import { useEffect, useState, type FormEvent } from "react";
import StatusBadge from "../../components/StatusBadge";
import StatusCard from "../../components/StatusCard";
import OwnerStats from "../../components/OwnerStats";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea, TextInput } from "../../components/Form";
import { restaurantApi } from "../../services/restaurant";
import { errorMessage } from "../../services/errors";
import type { RegistrationStatus, SupportRequestItem } from "../../types/api";

export default function OwnerDashboardPage() {
  const [status, setStatus] = useState<RegistrationStatus | null>(null);
  const [requests, setRequests] = useState<SupportRequestItem[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const [s, r] = await Promise.all([restaurantApi.registrationStatus(), restaurantApi.supportRequests()]);
      setStatus(s);
      setRequests(r);
    } catch (err) {
      setLoadError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function submitReconsideration(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setFormError(null);
    setNotice(null);
    try {
      await restaurantApi.requestReconsideration(subject.trim(), body.trim());
      setSubject("");
      setBody("");
      setNotice("Your request was sent to platform support. You will see the decision here.");
      await load();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (loadError) return <ErrorBanner message={loadError} />;
  if (!status) return <p className="text-slate-600">Loading…</p>;

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">{status.name}</h1>
        <div className="mt-2">
          <StatusBadge status={status.status} />
        </div>
      </div>

      {status.status === "ACTIVE" && <OwnerStats />}

      <StatusCard title="Registration status">
        {status.status === "PENDING_APPROVAL" && (
          <div className="space-y-2 text-sm text-slate-700">
            <p className="font-medium text-amber-800">Waiting for approval</p>
            <p>You can sign in and prepare everything now: menu, tables, look and feel, and table cards.</p>
            <p>Orders open once the platform approves your restaurant. You will see the change here.</p>
          </div>
        )}
        {status.status === "ACTIVE" && <p>Your restaurant is approved and can accept orders.</p>}
        {status.status === "REJECTED" && (
          <div className="space-y-2">
            <p>Your registration was not approved.</p>
            {status.rejection_reason && (
              <p className="text-sm">
                <strong>Reason:</strong> {status.rejection_reason}
              </p>
            )}
            <p className="text-sm text-slate-600">
              You can ask platform support to reconsider using the form below. Submitting a new registration is not possible.
            </p>
          </div>
        )}
        {(status.status === "SUSPENDED" || status.status === "RESTRICTED") && (
          <p>New orders are paused for this restaurant. Reason: {status.suspension_reason || "see platform notice"}.</p>
        )}
      </StatusCard>

      {status.status === "REJECTED" && (
        <StatusCard title="Ask for reconsideration">
          <SuccessBanner message={notice} />
          <ErrorBanner message={formError} />
          <form onSubmit={submitReconsideration} className="mt-3 space-y-4">
            <Field label="Subject">
              <TextInput value={subject} onChange={(e) => setSubject(e.target.value)} maxLength={200} required />
            </Field>
            <Field label="What has changed or what should we review?">
              <TextArea rows={5} value={body} onChange={(e) => setBody(e.target.value)} maxLength={4000} required />
            </Field>
            <Button type="submit" disabled={busy}>{busy ? "Sending…" : "Send request"}</Button>
          </form>
        </StatusCard>
      )}

      {requests.length > 0 && (
        <StatusCard title="Your requests">
          <ul className="space-y-3 text-sm">
            {requests.map((r) => (
              <li key={r.id} className="rounded-md border border-slate-200 p-3">
                <div className="font-medium">{r.subject}</div>
                <div className="text-slate-600">
                  {r.status === "CLOSED" ? `Decision: ${r.decision.toLowerCase()}` : "Waiting for a decision"}
                </div>
                {r.decision_reason && <div className="mt-1 text-slate-700">{r.decision_reason}</div>}
              </li>
            ))}
          </ul>
        </StatusCard>
      )}
    </div>
  );
}
