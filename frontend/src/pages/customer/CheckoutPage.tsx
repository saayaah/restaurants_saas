import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import PhoneInput, { toE164 } from "../../components/PhoneInput";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";
import { CustomerShell } from "./MenuPage";

// Dine-in is the only service offered for now.
const MODE = "dine_in";

export default function CheckoutPage() {
  const { token = "" } = useParams();
  const [searchParams] = useSearchParams();
  const tableToken = searchParams.get("t") ?? localStorage.getItem(`rs_table_${token}`) ?? "";
  const navigate = useNavigate();
  const [phone, setPhone] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cartPath = `/r/${token}/cart${tableToken ? `?t=${encodeURIComponent(tableToken)}` : ""}`;
  const phoneOk = /^[6-9]\d{9}$/.test(phone);

  async function getOtp(event: FormEvent) {
    event.preventDefault();
    if (!phoneOk || !tableToken) return;
    setBusy(true);
    setError(null);
    try {
      const started = await customerApi.startCheck(token, {
        phone: toE164(phone),
        mode: MODE,
        table_token: tableToken,
      });
      navigate(`/r/${token}/verify`, {
        state: { checkId: started.check_id, phone: toE164(phone), table: tableToken },
      });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <CustomerShell right={null}>
      <div className="mx-auto max-w-md">
        <div className="flex items-center justify-between py-2">
          <Link to={cartPath} aria-label="Back to cart" className="flex h-10 w-10 items-center justify-center text-[#252B29]">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" /></svg>
          </Link>
          <h1 className="text-lg font-semibold text-[#252B29]">Checkout</h1>
          <span aria-hidden="true" className="w-10" />
        </div>

        <div className="mt-4 space-y-6 rounded-2xl bg-white p-6 shadow-sm">
          <ErrorBanner message={error} />
          {!tableToken && (
            <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">
              Open the link on your table card to order. The link must end with the table code.
            </p>
          )}

          <form onSubmit={getOtp} className="space-y-3">
            <p className="font-semibold text-[#252B29]">Your phone number</p>
            <PhoneInput value={phone} onChange={setPhone} required />
            <button
              type="submit"
              disabled={busy || !phoneOk || !tableToken}
              className="w-full rounded-full bg-[#287653] py-4 font-semibold text-white disabled:opacity-40"
            >
              {busy ? "Sending…" : "Get OTP"}
            </button>
          </form>

          <div className="flex items-start gap-3 rounded-2xl bg-[#E8F2EC] p-4 text-sm text-[#252B29]">
            <span aria-hidden="true" className="mt-0.5 flex h-5 w-5 flex-none items-center justify-center rounded-full border border-[#287653] text-xs font-bold text-[#287653]">i</span>
            <span>An OTP is sent to your WhatsApp number for order confirmation.</span>
          </div>
        </div>
      </div>
    </CustomerShell>
  );
}
