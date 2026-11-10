import { useEffect, useState, type FormEvent } from "react";
import StatusCard from "../../components/StatusCard";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { restaurantApi } from "../../services/restaurant";
import { errorMessage } from "../../services/errors";
import type { StaffMember } from "../../types/api";

export default function StaffPage() {
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [phone, setPhone] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setStaff(await restaurantApi.staff());
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function add(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await restaurantApi.addStaff(phone.trim());
      setPhone("");
      setNotice("Kitchen account created. The staff member must verify their phone with the SMS code to activate it.");
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Kitchen staff</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />
      <StatusCard title="Add a kitchen account">
        <form onSubmit={add} className="space-y-4">
          <Field label="Staff phone number" hint="International format. The staff member receives the SMS code.">
            <TextInput value={phone} onChange={(e) => setPhone(e.target.value)} required />
          </Field>
          <Button type="submit" disabled={busy}>{busy ? "Adding…" : "Add staff member"}</Button>
        </form>
      </StatusCard>
      <StatusCard title="Current staff">
        {staff.length === 0 ? (
          <p className="text-sm text-slate-600">No kitchen accounts yet.</p>
        ) : (
          <ul className="divide-y divide-slate-200 text-sm">
            {staff.map((s) => (
              <li key={s.id} className="flex justify-between py-2">
                <span>{s.phone}</span>
                <span className="text-slate-600">{s.phone_verified ? "Active" : "Waiting for verification"}</span>
              </li>
            ))}
          </ul>
        )}
      </StatusCard>
    </div>
  );
}
