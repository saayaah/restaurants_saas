import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import StatusBadge from "../../components/StatusBadge";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea } from "../../components/Form";
import { adminApi } from "../../services/admin";
import { errorMessage } from "../../services/errors";
import type { AdminRegistrationDetail } from "../../types/api";

export default function RegistrationDetailPage() {
  const { id = "" } = useParams();
  const [detail, setDetail] = useState<AdminRegistrationDetail | null>(null);
  const [fullPhone, setFullPhone] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setDetail(await adminApi.registrationDetail(id));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, [id]);

  async function revealPhone() {
    setError(null);
    try {
      // The backend logs this access with your administrator ID and the time.
      setFullPhone(await adminApi.revealOwnerPhone(id, "REGISTRATION_REVIEW"));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function act(action: "approve" | "reject" | "suspend" | "reactivate") {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await adminApi.changeStatus(id, action, reason.trim());
      setReason("");
      setNotice("Decision recorded.");
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (!detail) return error ? <ErrorBanner message={error} /> : <p className="text-slate-600">Loading…</p>;

  const needsReason = detail.status === "PENDING_APPROVAL" || detail.status === "ACTIVE";

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">{detail.name}</h1>
        <StatusBadge status={detail.status} />
      </div>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Owner">
        <p className="text-sm">
          Phone: {fullPhone ?? detail.owner.phone}{" "}
          {!fullPhone && (
            <Button variant="ghost" className="ml-2 px-2 py-1 text-xs" onClick={revealPhone}>
              Show full number
            </Button>
          )}
        </p>
        <p className="text-sm">Email: {detail.owner.email}</p>
        {fullPhone && (
          <p className="mt-2 text-xs text-slate-500">This access has been recorded in the audit log.</p>
        )}
      </StatusCard>

      <StatusCard title="Registration">
        <p className="whitespace-pre-line text-sm">{detail.description || "No description provided."}</p>
      </StatusCard>

      <StatusCard title="Decisions">
        <div className="space-y-4">
          {needsReason && (
            <Field label="Reason (required to reject, suspend)">
              <TextArea rows={3} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} />
            </Field>
          )}
          <div className="flex flex-wrap gap-2">
            {detail.status === "PENDING_APPROVAL" && (
              <>
                <p className="w-full text-sm text-amber-800">
                  Call the owner on the number shown before approving. Confirm the restaurant is real and the details match.
                </p>
                <Button
                  disabled={busy}
                  onClick={() => {
                    if (window.confirm("Have you phoned the owner and confirmed the details? Approve only after the call.")) act("approve");
                  }}
                >
                  Approve
                </Button>
                <Button variant="danger" disabled={busy || !reason.trim()} onClick={() => act("reject")}>
                  Reject
                </Button>
              </>
            )}
            {detail.status === "ACTIVE" && (
              <Button variant="danger" disabled={busy || !reason.trim()} onClick={() => act("suspend")}>
                Suspend
              </Button>
            )}
            {detail.status === "SUSPENDED" && (
              <Button disabled={busy || !reason.trim()} onClick={() => act("reactivate")}>Reactivate</Button>
            )}
            {detail.status === "REJECTED" && (
              <p className="text-sm text-slate-600">
                Rejected registrations are reviewed through reconsideration requests.
              </p>
            )}
          </div>
          {detail.rejection_reason && (
            <p className="text-sm"><strong>Rejection reason:</strong> {detail.rejection_reason}</p>
          )}
        </div>
      </StatusCard>

      <StatusCard title="History">
        <ul className="space-y-2 text-sm">
          {detail.history.length === 0 && <li className="text-slate-600">No decisions yet.</li>}
          {detail.history.map((h, index) => (
            <li key={index}>
              {h.from_status} → {h.to_status} · {new Date(h.changed_at).toLocaleString()}
              {h.reason && <span className="text-slate-600"> — {h.reason}</span>}
            </li>
          ))}
        </ul>
      </StatusCard>
    </div>
  );
}
