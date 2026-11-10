import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { authApi } from "../../services/auth";
import { errorMessage, fieldErrors } from "../../services/errors";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";

export default function StaffActivatePage() {
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setErrors({});
    try {
      await authApi.verifyPhone(phone.trim(), code.trim(), password);
      setDone(true);
    } catch (err) {
      setErrors(fieldErrors(err));
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-sm p-6">
      <h1 className="mb-2 text-2xl font-semibold text-slate-900">Activate your kitchen account</h1>
      <p className="mb-6 text-sm text-slate-600">
        Your restaurant owner added your phone number. Enter the SMS code we sent you and choose a password.
      </p>
      <ErrorBanner message={error} />
      {done ? (
        <div className="space-y-4">
          <SuccessBanner message="Your account is active. You can now sign in." />
          <Link className="text-blue-700 underline" to="/login">Go to sign in</Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          <Field label="Phone number" error={errors.phone}>
            <TextInput value={phone} onChange={(e) => setPhone(e.target.value)} required />
          </Field>
          <Field label="SMS code" error={errors.code}>
            <TextInput inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} required />
          </Field>
          <Field label="Choose a password" error={errors.password} hint="At least 10 characters.">
            <TextInput
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="new-password"
              required
            />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">
            {busy ? "Activating…" : "Activate account"}
          </Button>
        </form>
      )}
    </div>
  );
}
