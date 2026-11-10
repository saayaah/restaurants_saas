import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { authApi } from "../../services/auth";
import { errorMessage, fieldErrors } from "../../services/errors";
import { Button, ErrorBanner, Field, SuccessBanner, TextArea, TextInput } from "../../components/Form";

type Step = "details" | "phone" | "email" | "done";

export default function RegisterPage() {
  const [step, setStep] = useState<Step>("details");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [restaurantName, setRestaurantName] = useState("");
  const [description, setDescription] = useState("");
  const [code, setCode] = useState("");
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

  const submitDetails = (event: FormEvent) => {
    event.preventDefault();
    return run(async () => {
      await authApi.register({
        phone: phone.trim(),
        email: email.trim(),
        password,
        restaurant_name: restaurantName.trim(),
        restaurant_description: description.trim(),
      });
      setStep("phone");
      setNotice("We sent a 6-digit code to your phone by SMS.");
    });
  };

  const submitPhoneCode = (event: FormEvent) => {
    event.preventDefault();
    return run(async () => {
      await authApi.verifyPhone(phone.trim(), code.trim());
      setCode("");
      setStep("email");
      setNotice("Phone verified. We sent a 6-digit code to your email.");
    });
  };

  const submitEmailCode = (event: FormEvent) => {
    event.preventDefault();
    return run(async () => {
      await authApi.verifyEmail(email.trim(), code.trim());
      setStep("done");
    });
  };

  const resend = (channel: "SMS" | "EMAIL") =>
    run(async () => {
      await authApi.resendCode(phone.trim(), channel);
      setNotice(channel === "SMS" ? "A new SMS code was sent if it is allowed." : "A new email code was sent if it is allowed.");
    });

  return (
    <div className="mx-auto max-w-md p-6">
      <h1 className="mb-2 text-2xl font-semibold text-slate-900">Register your restaurant</h1>
      <p className="mb-6 text-sm text-slate-600">
        Your restaurant can start receiving orders after a platform administrator approves it.
      </p>
      <div className="mb-6 flex gap-2 text-xs text-slate-500">
        <span className={step === "details" ? "font-semibold text-slate-900" : ""}>1. Details</span>
        <span>→</span>
        <span className={step === "phone" ? "font-semibold text-slate-900" : ""}>2. Phone code</span>
        <span>→</span>
        <span className={step === "email" ? "font-semibold text-slate-900" : ""}>3. Email code</span>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={notice} />

      {step === "details" && (
        <form onSubmit={submitDetails} className="mt-4 space-y-4">
          <Field label="Your phone number" error={errors.phone} hint="Used to sign in. International format.">
            <TextInput value={phone} onChange={(e) => setPhone(e.target.value)} required />
          </Field>
          <Field label="Your email" error={errors.email}>
            <TextInput type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </Field>
          <Field label="Password" error={errors.password} hint="At least 10 characters. Avoid common passwords.">
            <TextInput
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="new-password"
              required
            />
          </Field>
          <Field label="Restaurant name" error={errors.restaurant_name}>
            <TextInput value={restaurantName} onChange={(e) => setRestaurantName(e.target.value)} required />
          </Field>
          <Field label="Short description (optional)" error={errors.restaurant_description}>
            <TextArea rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">
            {busy ? "Submitting…" : "Continue"}
          </Button>
        </form>
      )}

      {step === "phone" && (
        <form onSubmit={submitPhoneCode} className="mt-4 space-y-4">
          <Field label="SMS code" error={errors.code} hint="The code expires after 5 minutes.">
            <TextInput inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} required />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">Verify phone</Button>
          <Button type="button" variant="ghost" disabled={busy} onClick={() => resend("SMS")} className="w-full">
            Send a new SMS code
          </Button>
        </form>
      )}

      {step === "email" && (
        <form onSubmit={submitEmailCode} className="mt-4 space-y-4">
          <Field label="Email code" error={errors.code} hint="The code expires after 5 minutes.">
            <TextInput inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} required />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">Verify email</Button>
          <Button type="button" variant="ghost" disabled={busy} onClick={() => resend("EMAIL")} className="w-full">
            Send a new email code
          </Button>
        </form>
      )}

      {step === "done" && (
        <div className="mt-4 space-y-4">
          <SuccessBanner message="Your details are verified. Your restaurant is now waiting for approval." />
          <p className="text-sm text-slate-600">
            You can sign in to check the status at any time. Orders can only be accepted after approval.
          </p>
          <Link className="inline-block text-blue-700 underline" to="/login">Go to sign in</Link>
        </div>
      )}
    </div>
  );
}
