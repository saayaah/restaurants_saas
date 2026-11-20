import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import axios from "axios";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useCart } from "../../app/cart";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";
import { CustomerShell } from "./MenuPage";

// Dine-in is the only service offered for now.
const MODE = "dine_in";
const RESEND_SECONDS = 60;
const MAX_SENDS = 3;

interface CheckState {
  checkId: string;
  phone: string;
  table: string;
}

function errorCode(err: unknown): string | undefined {
  if (!axios.isAxiosError(err)) return undefined;
  return (err.response?.data as { error?: { code?: string } } | undefined)?.error?.code;
}

function mmss(total: number): string {
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

export default function VerifyOtpPage() {
  const { token = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const cart = useCart(token);
  const state = location.state as CheckState | null;

  const [checkId, setCheckId] = useState<string | null>(state?.checkId ?? null);
  const [phone] = useState(state?.phone ?? "");
  const tableToken = state?.table ?? "";
  const [digits, setDigits] = useState<string[]>(["", "", "", "", "", ""]);
  const inputs = useRef<(HTMLInputElement | null)[]>([]);
  const [seconds, setSeconds] = useState(RESEND_SECONDS);
  const [sends, setSends] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [needsNewCode, setNeedsNewCode] = useState(false);

  const cartPath = `/r/${token}/cart${tableToken ? `?t=${encodeURIComponent(tableToken)}` : ""}`;
  const code = digits.join("");

  useEffect(() => {
    if (seconds <= 0) return;
    const timer = window.setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [seconds]);

  useEffect(() => {
    inputs.current[0]?.focus();
  }, []);

  if (!checkId || !phone) {
    return (
      <CustomerShell right={null}>
        <div className="mx-auto max-w-md space-y-4 p-6 text-center">
          <p className="text-sm text-[#5F6663]">This code has expired or the page was refreshed. Please start again from your cart.</p>
          <Link to={cartPath} className="font-medium text-[#287653] underline">Back to cart</Link>
        </div>
      </CustomerShell>
    );
  }

  function setDigit(index: number, value: string) {
    const clean = value.replace(/\D/g, "");
    const next = [...digits];
    if (clean.length > 1) {
      clean.slice(0, 6).split("").forEach((ch, i) => {
        next[i] = ch;
      });
      setDigits(next);
      inputs.current[Math.min(clean.length, 6) - 1]?.focus();
      return;
    }
    next[index] = clean;
    setDigits(next);
    if (clean && index < 5) inputs.current[index + 1]?.focus();
  }

  function onKeyDown(index: number, event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Backspace" && !digits[index] && index > 0) inputs.current[index - 1]?.focus();
  }

  async function verify(event: FormEvent) {
    event.preventDefault();
    if (!checkId || code.length !== 6) return;
    setBusy(true);
    setError(null);
    try {
      await customerApi.confirmCode(token, checkId, code);
      // Place the order that was waiting in the cart, then show the tracking page.
      if (cart.lines.length > 0) {
        try {
          await customerApi.placeOrder(token, {
            mode: MODE,
            items: cart.lines.map((l) => ({ menu_item_id: l.menu_item_id, quantity: l.quantity, option_ids: l.option_ids })),
            idempotency_key: crypto.randomUUID(),
          });
          cart.clear();
        } catch {
          // The session has started, so the cart can still be used. Go back and let the guest try again.
          navigate(cartPath, { replace: true });
          return;
        }
      }
      navigate(`/r/${token}/track`, { replace: true });
    } catch (err) {
      setError(errorMessage(err));
      const c = errorCode(err);
      if (c === "CODE_EXPIRED" || c === "ATTEMPTS_EXCEEDED" || c === "CODE_NOT_FOUND") setNeedsNewCode(true);
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    if (sends >= MAX_SENDS) return;
    setBusy(true);
    setError(null);
    try {
      const started = await customerApi.startCheck(token, { phone, mode: MODE, table_token: tableToken });
      setCheckId(started.check_id);
      setSends((n) => n + 1);
      setSeconds(RESEND_SECONDS);
      setDigits(["", "", "", "", "", ""]);
      setNeedsNewCode(false);
      inputs.current[0]?.focus();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const canResend = seconds === 0 && sends < MAX_SENDS && !busy;

  return (
    <CustomerShell right={null}>
      <div className="mx-auto max-w-md">
        <div className="flex items-center justify-between py-2">
          <Link to={cartPath} aria-label="Back to cart" className="flex h-10 w-10 items-center justify-center text-[#252B29]">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" /></svg>
          </Link>
          <h1 className="text-lg font-semibold text-[#252B29]">Verify OTP</h1>
          <span aria-hidden="true" className="w-10" />
        </div>

        <div className="mt-6 space-y-6 rounded-2xl bg-white p-6 text-center shadow-sm">
          <ErrorBanner message={error} />
          <p className="text-sm text-[#5F6663]">
            Enter the 6-digit OTP sent to
            <span className="mt-1 block font-semibold text-[#252B29]">{phone}</span>
          </p>

          <form onSubmit={verify} className="space-y-6">
            <div className="flex justify-center gap-2">
              {digits.map((digit, index) => (
                <input
                  key={index}
                  ref={(el) => {
                    inputs.current[index] = el;
                  }}
                  value={digit}
                  inputMode="numeric"
                  maxLength={6}
                  aria-label={`Digit ${index + 1}`}
                  onChange={(e) => setDigit(index, e.target.value)}
                  onKeyDown={(e) => onKeyDown(index, e)}
                  className="h-12 w-10 rounded-lg border border-[#E8EBE9] bg-[#F5F6F5] text-center text-lg font-semibold text-[#252B29] focus:outline-none focus:ring-2 focus:ring-[#287653] sm:w-12"
                />
              ))}
            </div>

            <div className="text-sm">
              {canResend ? (
                <button type="button" onClick={resend} className="font-medium text-[#287653] underline">Resend OTP</button>
              ) : (
                <p className="text-[#287653]">Resend OTP in <span className="font-semibold">{mmss(seconds)}</span></p>
              )}
              <p className="mt-1 text-xs text-[#5F6663]">Resends left: {Math.max(0, MAX_SENDS - sends)}</p>
            </div>

            {needsNewCode ? (
              <Link to={cartPath} className="block w-full rounded-full bg-[#287653] py-4 font-semibold text-white">Start again from your cart</Link>
            ) : (
              <button
                type="submit"
                disabled={busy || code.length !== 6}
                className="w-full rounded-full bg-[#287653] py-4 font-semibold text-white disabled:opacity-40"
              >
                {busy ? "Checking…" : "Verify & Confirm"}
              </button>
            )}
          </form>
        </div>
      </div>
    </CustomerShell>
  );
}
