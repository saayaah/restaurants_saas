import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { passwordResetApi } from "../../services/passwordReset";
import { errorMessage, fieldErrors } from "../../services/errors";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";

type Step = "email" | "reset" | "done";

/** Reset a forgotten password with the code sent to the account's email. */
export default function ForgotPasswordPage() {
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    setNotice(null);
    setErrors({});
    try {
      await action();
    } catch (err) {
      setErrors(fieldErrors(err));
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const sendCode = (event: FormEvent) => {
    event.preventDefault();
    return run(async () => {
      await passwordResetApi.forgot(email.trim());
      setStep("reset");
      setNotice("If an account uses this email, a reset code has been sent. Check your inbox and spam folder.");
    });
  };

  const resetPassword = (event: FormEvent) => {
    event.preventDefault();
    return run(async () => {
      await passwordResetApi.reset(email.trim(), code.trim(), password);
      setStep("done");
    });
  };

  return (
    <div className="mx-auto max-w-md p-6">
      <h1 className="mb-2 text-2xl font-semibold text-slate-900">Reset your password</h1>
      <p className="mb-6 text-sm text-slate-600">We send a code to the email on your account.</p>

      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      {step === "email" && (
        <form onSubmit={sendCode} className="mt-4 space-y-4">
          <Field label="Your email" error={errors.email}>
            <TextInput type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">Send reset code</Button>
        </form>
      )}

      {step === "reset" && (
        <form onSubmit={resetPassword} className="mt-4 space-y-4">
          <Field label="Reset code" error={errors.code} hint="The code expires after 5 minutes.">
            <TextInput inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} required />
          </Field>
          <Field label="New password" error={errors.new_password} hint="At least 10 characters. Avoid common passwords.">
            <TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">Set new password</Button>
          <Button type="button" variant="ghost" disabled={busy} onClick={() => setStep("email")} className="w-full">
            Use a different email
          </Button>
        </form>
      )}

      {step === "done" && (
        <div className="mt-4 space-y-4">
          <SuccessBanner message="Your password has been changed. You can sign in now." />
          <Link className="inline-block text-blue-700 underline" to="/login">Go to sign in</Link>
        </div>
      )}
    </div>
  );
}
