import { useEffect, useRef, useState, type FormEvent } from "react";
import axios from "axios";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useCart } from "../../app/cart";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { Button, ErrorBanner, Field, SuccessBanner, TextInput } from "../../components/Form";
import { CustomerShell } from "./MenuPage";
import type { CartIssue, CartValidation, SessionView } from "../../types/api";

const MODE_LABELS: Record<string, string> = {
  dine_in: "Dine-in (I'm at a table)",
  self_service: "Self-service (pick up at the counter)",
};

function issuesFrom(err: unknown): CartIssue[] {
  if (!axios.isAxiosError(err)) return [];
  const body = err.response?.data as { error?: { details?: { issues?: CartIssue[] } } } | undefined;
  return body?.error?.details?.issues ?? [];
}

function errorCode(err: unknown): string | undefined {
  if (!axios.isAxiosError(err)) return undefined;
  return (err.response?.data as { error?: { code?: string } } | undefined)?.error?.code;
}

export default function CartPage() {
  const { token = "" } = useParams();
  const navigate = useNavigate();
  const cart = useCart(token);

  const [modes, setModes] = useState<string[]>([]);
  const [accepting, setAccepting] = useState(true);
  const [session, setSession] = useState<SessionView | null>(null);
  const [sessionChecked, setSessionChecked] = useState(false);
  const [mode, setMode] = useState("");
  const [totals, setTotals] = useState<CartValidation | null>(null);
  const [issues, setIssues] = useState<CartIssue[]>([]);
  const [tableNumber, setTableNumber] = useState("");
  const [phone, setPhone] = useState("");
  const [checkId, setCheckId] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // One key per cart submission. A retry after a network failure reuses it, so the order is not duplicated (D-048).
  const submitKey = useRef<string | null>(null);

  useEffect(() => {
    customerApi
      .menu(token)
      .then((menu) => {
        const available = menu.restaurant.enabled_modes.filter((m) => m in MODE_LABELS);
        setModes(available);
        setMode((current) => current || available[0] || "");
        setAccepting(menu.restaurant.accepting_orders);
      })
      .catch((err) => setError(errorMessage(err)));
    customerApi
      .session(token)
      .then((view) => setSession(view))
      .catch(() => setSession(null))
      .finally(() => setSessionChecked(true));
  }, [token]);

  useEffect(() => {
    if (!mode || cart.lines.length === 0) {
      setTotals(null);
      setIssues([]);
      return;
    }
    const items = cart.lines.map((l) => ({ menu_item_id: l.menu_item_id, quantity: l.quantity, option_ids: l.option_ids }));
    customerApi
      .validateCart(token, mode, items)
      .then((result) => {
        setTotals(result);
        setIssues([]);
      })
      .catch((err) => {
        setTotals(null);
        const list = issuesFrom(err);
        setIssues(list);
        if (list.length === 0) setError(errorMessage(err));
      });
  }, [token, mode, cart.lines]);

  // With a session, the mode is fixed by the session, not chosen again.
  const effectiveMode = session ? (session.mode as string) : mode;

  async function sendCode(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const started = await customerApi.startCheck(token, {
        phone: phone.trim(),
        mode,
        table_number: mode === "dine_in" ? tableNumber.trim() : "",
      });
      setCheckId(started.check_id);
      setNotice("We sent a 6-digit code to your phone.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirmCode(event: FormEvent) {
    event.preventDefault();
    if (!checkId) return;
    setBusy(true);
    setError(null);
    try {
      const view = await customerApi.confirmCode(token, checkId, code.trim());
      setSession(view);
      setCheckId(null);
      setCode("");
      setNotice(view.restored ? "Welcome back. Your table session is restored." : "Your table session has started.");
    } catch (err) {
      const message = errorMessage(err);
      setError(message);
      if (errorCode(err) === "CODE_EXPIRED" || errorCode(err) === "ATTEMPTS_EXCEEDED") setCheckId(null);
    } finally {
      setBusy(false);
    }
  }

  async function placeOrder() {
    if (!effectiveMode || cart.lines.length === 0) return;
    if (!submitKey.current) submitKey.current = crypto.randomUUID();
    setBusy(true);
    setError(null);
    try {
      const order = await customerApi.placeOrder(token, {
        mode: effectiveMode,
        items: cart.lines.map((l) => ({ menu_item_id: l.menu_item_id, quantity: l.quantity, option_ids: l.option_ids })),
        idempotency_key: submitKey.current,
      });
      submitKey.current = null;
      cart.clear();
      setNotice(`Order #${order.display_number} sent to the kitchen.`);
      navigate(`/r/${token}/session`, { replace: true });
    } catch (err) {
      const list = issuesFrom(err);
      if (list.length) setIssues(list);
      if (errorCode(err) === "SESSION_EXPIRED" || errorCode(err) === "SESSION_REQUIRED" || errorCode(err) === "SESSION_CLOSED") {
        setSession(null);
      }
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const readyToOrder = cart.lines.length > 0 && issues.length === 0 && accepting;
  const canSendCode = Boolean(mode) && phone.trim().length > 0 && (mode !== "dine_in" || tableNumber.trim().length > 0) && accepting;

  return (
    <CustomerShell right={<Link to={`/r/${token}`} className="text-sm text-blue-700 underline">Back to menu</Link>}>
      <h1 className="text-xl font-semibold text-slate-900">Your order</h1>
      <div className="mt-3 space-y-3">
        <ErrorBanner message={error} />
        <SuccessBanner message={notice} />
        {!accepting && <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">This restaurant is not taking orders right now.</p>}
        {session && (
          <p className="rounded-md bg-slate-100 p-3 text-sm text-slate-700">
            {session.mode === "dine_in" ? `Table ${session.table_number}` : "Self-service"} · your session is active.{" "}
            <Link className="text-blue-700 underline" to={`/r/${token}/session`}>See your orders</Link>
          </p>
        )}
      </div>

      {cart.lines.length === 0 ? (
        <p className="mt-6 text-sm text-slate-600">
          Your cart is empty. <Link className="text-blue-700 underline" to={`/r/${token}`}>Browse the menu</Link>.
        </p>
      ) : (
        <>
          <ul className="mt-4 divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
            {cart.lines.map((line) => (
              <li key={line.key} className="flex items-center justify-between gap-3 p-3 text-sm">
                <div>
                  <div className="font-medium">{line.name}</div>
                  {line.optionNames.length > 0 && <div className="text-xs text-slate-600">{line.optionNames.join(", ")}</div>}
                </div>
                <div className="flex items-center gap-2">
                  <button type="button" className="rounded border px-2" onClick={() => cart.setQuantity(line.key, line.quantity - 1)}>−</button>
                  <span>{line.quantity}</span>
                  <button type="button" className="rounded border px-2" onClick={() => cart.setQuantity(line.key, line.quantity + 1)}>+</button>
                </div>
              </li>
            ))}
          </ul>

          {issues.length > 0 && (
            <ul className="mt-3 space-y-1 rounded-md bg-red-50 p-3 text-sm text-red-800">
              {issues.map((issue, index) => (
                <li key={index}>{issue.message}</li>
              ))}
            </ul>
          )}
          {totals && <p className="mt-4 text-right text-lg font-semibold">Total ₹{totals.total}</p>}

          <div className="mt-6 space-y-4 rounded-lg border border-slate-200 bg-white p-4">
            {!sessionChecked && <p className="text-sm text-slate-600">Checking your session…</p>}

            {sessionChecked && !session && (
              <>
                {modes.length === 0 && (
                  <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">
                    This restaurant has not chosen its ordering options yet. Please ask the staff.
                  </p>
                )}
                <Field label="How will you eat?">
                  <select className="w-full rounded-md border border-slate-300 bg-white px-3 py-2" value={mode} onChange={(e) => setMode(e.target.value)} disabled={checkId !== null}>
                    {modes.map((m) => (
                      <option key={m} value={m}>{MODE_LABELS[m]}</option>
                    ))}
                  </select>
                </Field>

                {!checkId ? (
                  <form onSubmit={sendCode} className="space-y-3">
                    {mode === "dine_in" && (
                      <Field label="Table number" hint="Written on your table">
                        <TextInput value={tableNumber} onChange={(e) => setTableNumber(e.target.value)} maxLength={10} required />
                      </Field>
                    )}
                    <Field label="Your phone number" hint="We send a one-time code. Your number is not kept after the session starts.">
                      <TextInput value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+919876543210" required />
                    </Field>
                    <Button type="submit" disabled={busy || !canSendCode}>Send code</Button>
                  </form>
                ) : (
                  <form onSubmit={confirmCode} className="space-y-3">
                    <Field label="Code from SMS">
                      <TextInput inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} required />
                    </Field>
                    <Button type="submit" disabled={busy}>Confirm code</Button>
                  </form>
                )}
              </>
            )}

            {sessionChecked && session !== null && (
              <Button type="button" onClick={placeOrder} disabled={busy || !readyToOrder} className="w-full">
                {busy ? "Sending order…" : "Place order"}
              </Button>
            )}
          </div>
        </>
      )}
    </CustomerShell>
  );
}
