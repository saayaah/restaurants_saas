import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { authApi } from "../../services/auth";
import { signupApi } from "../../services/signup";
import { errorMessage } from "../../services/errors";
import PhoneInput, { toE164 } from "../../components/PhoneInput";
import { COUNTRIES, INDIAN_STATES } from "../../app/indianStates";

const input =
  "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-violet-600";
const otpButton =
  "rounded-md bg-violet-700 px-4 py-2 text-sm font-medium text-white hover:bg-violet-800 disabled:opacity-40";
const verifyButton =
  "rounded-md border border-violet-300 bg-violet-100 px-4 py-2 text-sm font-medium text-violet-800 disabled:opacity-40";
const submitButton =
  "w-full rounded-md bg-violet-700 px-4 py-3 text-sm font-semibold text-white hover:bg-violet-800 disabled:opacity-40";
const PASSWORD_RULE = /^(?=.*[A-Za-z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$/;

function Label({ children, required = true }: { children: ReactNode; required?: boolean }) {
  return (
    <label className="mb-1 block text-sm font-medium text-slate-800">
      {children}
      {required && <span className="text-red-600"> *</span>}
    </label>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-4">
      <h2 className="border-t border-slate-200 pt-5 text-base font-semibold text-slate-900">{title}</h2>
      {children}
    </section>
  );
}

/** The client's sign-up form. Email and phone are verified before the details are submitted. */
export default function RegisterPage() {
  const [ownerName, setOwnerName] = useState("");
  const [restaurantName, setRestaurantName] = useState("");
  const [licenceId, setLicenceId] = useState("");
  const [phone, setPhone] = useState("");
  const [phoneOtp, setPhoneOtp] = useState("");
  const [phoneVerified, setPhoneVerified] = useState(false);
  const [phoneNote, setPhoneNote] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [emailOtp, setEmailOtp] = useState("");
  const [emailVerified, setEmailVerified] = useState(false);
  const [pincode, setPincode] = useState("");
  const [city, setCity] = useState("");
  const [state, setState] = useState("");
  const [country, setCountry] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [description, setDescription] = useState("");
  const [phoneRequired, setPhoneRequired] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  useEffect(() => {
    signupApi.config().then((c) => setPhoneRequired(c.phone_verification_required)).catch(() => undefined);
  }, []);

  const phoneOk = /^[6-9]\d{9}$/.test(phone);
  const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
  const passwordOk = PASSWORD_RULE.test(password);
  const passwordsMatch = password.length > 0 && password === confirmPassword;
  const canSubmit =
    !busy &&
    ownerName.trim() !== "" &&
    restaurantName.trim() !== "" &&
    licenceId.trim().length >= 5 &&
    phoneOk &&
    emailVerified &&
    (!phoneRequired || phoneVerified) &&
    /^\d{6}$/.test(pincode) &&
    city.trim() !== "" &&
    state !== "" &&
    country !== "" &&
    passwordOk &&
    passwordsMatch;

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await action();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const getEmailOtp = () => {
    if (!emailOk || !phoneOk) {
      setError("Enter your phone number and email first.");
      return;
    }
    return run(async () => {
      await signupApi.emailCode(email.trim(), toE164(phone));
      setNotice("OTP has been sent to your email.");
    });
  };

  const verifyEmailOtp = () =>
    run(async () => {
      await authApi.verifyEmail(email.trim(), emailOtp.trim());
      setEmailVerified(true);
      setNotice("Email address verified successfully.");
    });

  const getPhoneOtp = () => {
    if (!phoneOk) {
      setError("Enter a valid 10-digit mobile number first.");
      return;
    }
    return run(async () => {
      try {
        await signupApi.phoneCode(toE164(phone));
        setPhoneNote("OTP has been sent to your phone.");
      } catch (err) {
        // SMS is not connected yet. The owner can still continue while the phone code is switched off.
        setPhoneNote(errorMessage(err));
      }
    });
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    return run(async () => {
      await authApi.register({
        owner_name: ownerName.trim(),
        phone: toE164(phone),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        restaurant_name: restaurantName.trim(),
        licence_id: licenceId.trim(),
        restaurant_description: description.trim(),
        pincode,
        city: city.trim(),
        state,
        country,
      });
      setDone(true);
    });
  };

  if (done) {
    return (
      <div className="mx-auto max-w-xl space-y-4 p-6">
        <h1 className="text-2xl font-semibold text-slate-900">Your restaurant account is created</h1>
        <p className="text-sm text-slate-700">Your restaurant is waiting for approval. Sign in with your phone number to check its status.</p>
        <Link className="inline-block text-violet-700 underline" to="/login">Go to sign in</Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl p-6">
      <h1 className="text-3xl font-semibold text-slate-900">Create Your Restaurant Account</h1>
      <p className="mb-6 text-sm text-slate-600">Register your restaurant to get started.</p>

      {error && <p className="mb-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {notice && <p className="mb-4 rounded-md border border-green-200 bg-green-50 p-3 text-sm text-green-800">{notice}</p>}

      <form onSubmit={submit} className="space-y-2">
        <Section title="Restaurant & Owner Details">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label>Your Name</Label>
              <input className={input} placeholder="Enter your name" value={ownerName} onChange={(e) => setOwnerName(e.target.value)} maxLength={120} />
            </div>
            <div>
              <Label>Restaurant Name</Label>
              <input className={input} placeholder="Enter restaurant name" value={restaurantName} onChange={(e) => setRestaurantName(e.target.value)} maxLength={120} />
            </div>
          </div>
          <div>
            <Label>Restaurant Licence ID</Label>
            <input className={input} placeholder="Enter licence ID" value={licenceId} onChange={(e) => setLicenceId(e.target.value)} maxLength={30} />
          </div>

          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <div>
              <Label>Phone Number</Label>
              <PhoneInput value={phone} onChange={(digits) => { setPhone(digits); setPhoneVerified(false); }} />
              <p className="mt-1 text-xs text-slate-500">A 10-digit Indian mobile number, starting with 6, 7, 8 or 9.</p>
            </div>
            <button type="button" className={otpButton} disabled={busy || !phoneOk || phoneVerified} onClick={getPhoneOtp}>Get OTP</button>
          </div>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <div>
              <Label>Enter Phone OTP</Label>
              <input className={input} inputMode="numeric" maxLength={6} placeholder="Enter 6 digit OTP" value={phoneOtp} onChange={(e) => setPhoneOtp(e.target.value.replace(/\D/g, ""))} />
            </div>
            <button type="button" className={verifyButton} disabled={busy || phoneOtp.length !== 6 || phoneVerified} onClick={() => setNotice("Phone verification is not available yet.")}>Verify</button>
          </div>
          {phoneNote && <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">{phoneNote}</p>}
          {phoneVerified && <p className="rounded-md bg-green-50 p-3 text-sm text-green-800">Phone number verified successfully!</p>}

          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <div>
              <Label>Email Address</Label>
              <input className={input} type="email" placeholder="Enter email address" value={email} onChange={(e) => { setEmail(e.target.value); setEmailVerified(false); }} />
            </div>
            <button type="button" className={otpButton} disabled={busy || !emailOk || emailVerified} onClick={getEmailOtp}>Get OTP</button>
          </div>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <div>
              <Label>Enter Email OTP</Label>
              <input className={input} inputMode="numeric" maxLength={6} placeholder="Enter 6 digit OTP" value={emailOtp} onChange={(e) => setEmailOtp(e.target.value.replace(/\D/g, ""))} />
            </div>
            <button type="button" className={verifyButton} disabled={busy || emailOtp.length !== 6 || emailVerified} onClick={verifyEmailOtp}>Verify</button>
          </div>
          {emailVerified && <p className="rounded-md bg-green-50 p-3 text-sm text-green-800">Email address verified successfully!</p>}
        </Section>

        <Section title="Restaurant Location">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label>Pincode</Label>
              <input className={input} inputMode="numeric" placeholder="Enter pincode" maxLength={6} value={pincode} onChange={(e) => setPincode(e.target.value.replace(/\D/g, ""))} />
            </div>
            <div>
              <Label>City</Label>
              <input className={input} placeholder="Enter city" value={city} onChange={(e) => setCity(e.target.value)} maxLength={80} />
            </div>
            <div>
              <Label>State</Label>
              <select className={input} value={state} onChange={(e) => setState(e.target.value)}>
                <option value="">Select state</option>
                {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <Label>Country</Label>
              <select className={input} value={country} onChange={(e) => setCountry(e.target.value)}>
                <option value="">Select country</option>
                {COUNTRIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>
        </Section>

        <Section title="Account Security">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label>Password</Label>
              <div className="flex">
                <input className={input} type={showPassword ? "text" : "password"} placeholder="Create a password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
                <button type="button" className="ml-2 text-sm text-slate-600" onClick={() => setShowPassword(!showPassword)}>{showPassword ? "Hide" : "Show"}</button>
              </div>
            </div>
            <div>
              <Label>Re-enter Password</Label>
              <div className="flex">
                <input className={input} type={showConfirm ? "text" : "password"} placeholder="Re-enter your password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" />
                <button type="button" className="ml-2 text-sm text-slate-600" onClick={() => setShowConfirm(!showConfirm)}>{showConfirm ? "Hide" : "Show"}</button>
              </div>
            </div>
          </div>
          <p className="text-xs text-slate-500">Use at least 8 characters with a mix of letters, numbers and a symbol.</p>
          {password && !passwordOk && <p className="text-xs text-red-700">The password does not meet the rule yet.</p>}
          {confirmPassword && !passwordsMatch && <p className="text-xs text-red-700">The passwords do not match yet.</p>}
        </Section>

        <Section title="Additional Information">
          <div>
            <Label required={false}>Description (Optional)</Label>
            <textarea className={input} rows={4} placeholder="Tell us more about your restaurant..." maxLength={500} value={description} onChange={(e) => setDescription(e.target.value)} />
            <p className="text-right text-xs text-slate-500">{description.length} / 500</p>
          </div>
        </Section>

        <div className="pt-4">
          <button type="submit" className={submitButton} disabled={!canSubmit}>Create Restaurant Account</button>
        </div>
      </form>
    </div>
  );
}
