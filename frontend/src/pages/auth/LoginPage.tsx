import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth, homeFor } from "../../app/AuthContext";
import { errorMessage } from "../../services/errors";
import { Button, ErrorBanner, Field, TextInput } from "../../components/Form";

export default function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const me = await signIn(phone.trim(), password);
      const from = (location.state as { from?: string } | null)?.from;
      navigate(from ?? homeFor(me), { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-sm p-6">
      <h1 className="mb-6 text-2xl font-semibold text-slate-900">Sign in</h1>
      <form onSubmit={onSubmit} className="space-y-4">
        <ErrorBanner message={error} />
        <Field label="Phone number" hint="International format, for example +919876543210">
          <TextInput value={phone} onChange={(e) => setPhone(e.target.value)} autoComplete="tel" required />
        </Field>
        <Field label="Password">
          <TextInput
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </Field>
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      <div className="mt-6 space-y-2 text-sm text-slate-600">
        <p>
          New restaurant? <Link className="text-blue-700 underline" to="/register">Register your restaurant</Link>
        </p>
        <p>
          Kitchen staff? <Link className="text-blue-700 underline" to="/staff/activate">Activate your account</Link>
        </p>
      </div>
    </div>
  );
}
