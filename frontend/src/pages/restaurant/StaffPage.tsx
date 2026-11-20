import { useEffect, useState, type FormEvent } from "react";
import StatusCard from "../../components/StatusCard";
import PhoneInput, { toE164 } from "../../components/PhoneInput";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { staffApi, type KitchenStaff } from "../../services/staff";
import { errorMessage } from "../../services/errors";

/** Kitchen accounts. The owner sets each member's first password; members can be deactivated or reset. */
export default function StaffPage() {
  const [staff, setStaff] = useState<KitchenStaff[]>([]);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [resetFor, setResetFor] = useState<string | null>(null);
  const [resetPassword, setResetPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setStaff(await staffApi.list());
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  const passwordOk = password.length >= 8 && password === confirm;

  async function act(action: () => Promise<unknown>, message: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await action();
      setNotice(message);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    await act(async () => {
      await staffApi.add(name.trim(), toE164(phone), password);
      setName("");
      setPhone("");
      setPassword("");
      setConfirm("");
    }, "Kitchen account created. The staff member can sign in now with their phone number and password.");
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Kitchen staff</h1>
      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      <StatusCard title="Add a kitchen member">
        <form onSubmit={add} className="grid gap-4 sm:grid-cols-2">
          <Field label="Name">
            <TextInput value={name} onChange={(e) => setName(e.target.value)} maxLength={120} required />
          </Field>
          <Field label="Phone number" hint="They sign in with this number.">
            <PhoneInput value={phone} onChange={setPhone} required />
          </Field>
          <Field label="First password" hint="At least 8 characters, with a letter, a number and a symbol.">
            <TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required />
          </Field>
          <Field label="Re-enter password">
            <TextInput type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} autoComplete="new-password" required />
          </Field>
          <div className="sm:col-span-2">
            <Button type="submit" disabled={busy || phone.length !== 10 || !name.trim() || !passwordOk}>
              {busy ? "Adding…" : "Add kitchen member"}
            </Button>
          </div>
        </form>
      </StatusCard>

      <StatusCard title="Current kitchen members">
        {staff.length === 0 ? (
          <p className="text-sm text-slate-600">No kitchen members yet.</p>
        ) : (
          <ul className="divide-y divide-slate-200 text-sm">
            {staff.map((s) => (
              <li key={s.id} className="space-y-2 py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span>
                    <strong>{s.name || "Kitchen member"}</strong> · {s.phone}
                  </span>
                  <span className={s.is_active ? "text-green-700" : "text-slate-500"}>{s.is_active ? "Active" : "Deactivated"}</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="ghost"
                    className="px-3 py-1 text-xs"
                    disabled={busy}
                    onClick={() => act(() => staffApi.setActive(s.id, !s.is_active), s.is_active ? "Account deactivated. It can no longer sign in." : "Account reactivated.")}
                  >
                    {s.is_active ? "Deactivate" : "Reactivate"}
                  </Button>
                  <Button variant="ghost" className="px-3 py-1 text-xs" disabled={busy} onClick={() => { setResetFor(resetFor === s.id ? null : s.id); setResetPassword(""); }}>
                    Set new password
                  </Button>
                </div>
                {resetFor === s.id && (
                  <div className="flex flex-wrap items-end gap-2">
                    <Field label="New password">
                      <TextInput type="password" value={resetPassword} onChange={(e) => setResetPassword(e.target.value)} autoComplete="new-password" />
                    </Field>
                    <Button
                      disabled={busy || resetPassword.length < 8}
                      onClick={() => act(async () => { await staffApi.resetPassword(s.id, resetPassword); setResetFor(null); }, "Password changed. Share it with the staff member in person.")}
                    >
                      Save password
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </StatusCard>
    </div>
  );
}
