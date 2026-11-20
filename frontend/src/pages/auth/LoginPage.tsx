import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth, homeFor } from "../../app/AuthContext";
import { errorMessage } from "../../services/errors";
import PhoneInput, { toE164 } from "../../components/PhoneInput";
import { brandingApi } from "../../services/branding";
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
      const me = await signIn(toE164(phone), password);
      const from = (location.state as { from?: string } | null)?.from;
      if (from) {
        navigate(from, { replace: true });
        return;
      }
      if (me.memberships.some((m) => m.role === "OWNER")) {
        // Owners are offered the look setup once; they can skip it and change it later.
        const branding = await brandingApi.get().catch(() => null);
        navigate(branding && !branding.setup_done ? "/owner/theme" : "/owner", { replace: true });
        return;
      }
      navigate(homeFor(me), { replace: true });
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
        <Field label="Phone number" hint="Enter the 10 digits. +91 is added for you.">
          <PhoneInput value={phone} onChange={setPhone} required />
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
        <p className="text-right text-sm"><Link className="text-blue-700 underline" to="/forgot-password">Forgot password?</Link></p>
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      <div className="mt-6 space-y-2 text-sm text-slate-600">
        <p>
          New restaurant? <Link className="text-blue-700 underline" to="/register">Register your restaurant</Link>
        </p>
        <p>
          Kitchen staff? Ask your owner for your phone number and password.
        </p>
      </div>
    </div>
  );
}
