import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useCart, type CartLine } from "../../app/cart";
import { customerApi } from "../../services/customer";
import { errorMessage } from "../../services/errors";
import { ErrorBanner, SuccessBanner } from "../../components/Form";
import { CustomerShell, lookFromBranding, type BrandLook } from "./MenuPage";
import type { CartIssue, CartValidation, PublicMenu, SessionView } from "../../types/api";

// Dine-in is the only service offered for now. Guests never choose it.
const MODE = "dine_in";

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
  const [searchParams] = useSearchParams();
  const tableToken = searchParams.get("t") ?? localStorage.getItem(`rs_table_${token}`) ?? "";
  const navigate = useNavigate();
  const cart = useCart(token);

  const [accepting, setAccepting] = useState(true);
  const [look, setLook] = useState<BrandLook | undefined>(undefined);
  const [menuData, setMenuData] = useState<PublicMenu | null>(null);
  const [session, setSession] = useState<SessionView | null>(null);
  const [sessionChecked, setSessionChecked] = useState(false);
  const [totals, setTotals] = useState<CartValidation | null>(null);
  const [issues, setIssues] = useState<CartIssue[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // One key per cart submission. A retry after a network failure reuses it, so the order is not duplicated (D-048).
  const submitKey = useRef<string | null>(null);

  useEffect(() => {
    customerApi
      .menu(token)
      .then((menu) => {
        setMenuData(menu);
        setAccepting(menu.restaurant.accepting_orders);
        setLook(lookFromBranding(menu.restaurant.branding));
      })
      .catch((err) => setError(errorMessage(err)));
    customerApi
      .session(token)
      .then((view) => setSession(view))
      .catch(() => setSession(null))
      .finally(() => setSessionChecked(true));
  }, [token]);

  useEffect(() => {
    if (cart.lines.length === 0) {
      setTotals(null);
      setIssues([]);
      return;
    }
    const items = cart.lines.map((l) => ({ menu_item_id: l.menu_item_id, quantity: l.quantity, option_ids: l.option_ids }));
    customerApi
      .validateCart(token, MODE, items)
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
  }, [token, cart.lines]);

  async function placeOrder() {
    if (cart.lines.length === 0) return;
    if (!submitKey.current) submitKey.current = crypto.randomUUID();
    setBusy(true);
    setError(null);
    try {
      await customerApi.placeOrder(token, {
        mode: MODE,
        items: cart.lines.map((l) => ({ menu_item_id: l.menu_item_id, quantity: l.quantity, option_ids: l.option_ids })),
        idempotency_key: submitKey.current,
      });
      submitKey.current = null;
      cart.clear();
      setNotice("Your order was sent to the kitchen.");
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
  const primary = look?.primary ?? "#287653";

  // The price of one portion. Lines added since prices were introduced carry it; older lines get it from the menu.
  const priceOf = (line: CartLine): number | undefined => {
    if (line.unitPrice !== undefined) return line.unitPrice;
    if (!menuData) return undefined;
    for (const category of menuData.categories) {
      const item = category.items.find((i) => i.id === line.menu_item_id);
      if (item) {
        const extras = item.modifier_groups
          .flatMap((g) => g.options)
          .filter((o) => line.option_ids.includes(o.id))
          .reduce((sum, o) => sum + Number(o.extra_price), 0);
        return Number(item.price) + extras;
      }
    }
    return undefined;
  };
  const subtotal = cart.lines.every((l) => priceOf(l) !== undefined)
    ? cart.lines.reduce((sum, l) => sum + (priceOf(l) ?? 0) * l.quantity, 0)
    : Number(totals?.total ?? 0);

  return (
    <CustomerShell look={look} right={null}>
      <div className="mx-auto max-w-2xl">
        <div className="flex items-center justify-between py-2">
          <Link to={`/r/${token}`} aria-label="Back to menu" className="flex h-10 w-10 items-center justify-center text-[#252B29]">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" /></svg>
          </Link>
          <h1 className="text-lg font-semibold text-[#252B29]">Your cart</h1>
          {cart.lines.length > 0 ? (
            <button
              type="button"
              aria-label="Clear cart"
              onClick={() => {
                if (window.confirm("Remove everything from your cart?")) cart.clear();
              }}
              className="flex h-10 w-10 items-center justify-center text-[#252B29]"
            >
              <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" /></svg>
            </button>
          ) : (
            <span aria-hidden="true" className="w-10" />
          )}
        </div>

        <div className="mt-2 space-y-3">
          <ErrorBanner message={error} />
          <SuccessBanner message={notice} />
          {!accepting && <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">This restaurant is not taking orders right now.</p>}
          {session && (
            <p className="rounded-md bg-[#E8F2EC] p-3 text-sm text-[#252B29]">
              {session.mode === "dine_in" ? `Table ${session.table_number}` : "Self-service"} · your session is active.{" "}
              <Link className="font-medium text-[#287653] underline" to={`/r/${token}/session`}>See your orders</Link>
            </p>
          )}
        </div>

        {cart.lines.length === 0 ? (
          <p className="mt-10 text-center text-sm text-[#5F6663]">
            Your cart is empty. <Link className="font-medium text-[#287653] underline" to={`/r/${token}`}>Browse the menu</Link>.
          </p>
        ) : (
          <>
            <ul className="mt-4 space-y-3">
              {cart.lines.map((line) => (
                <li key={line.key} className="flex items-center gap-4 rounded-2xl bg-white p-3 shadow-sm">
                  <span aria-hidden="true" className="h-20 w-20 flex-none rounded-xl bg-[#E8F2EC]" />
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold text-[#252B29]">{line.name}</span>
                    {priceOf(line) !== undefined && <span className="block text-sm text-[#5F6663]">₹{(priceOf(line) ?? 0).toFixed(2)}</span>}
                    {line.optionNames.length > 0 && <span className="block text-xs text-[#5F6663]">{line.optionNames.join(", ")}</span>}
                    <span className="mt-2 flex items-center gap-3">
                      <button
                        type="button"
                        aria-label={`Remove one ${line.name}`}
                        onClick={() => cart.setQuantity(line.key, line.quantity - 1)}
                        className="flex h-8 w-8 items-center justify-center rounded-full border border-[#E8EBE9] text-lg text-[#252B29]"
                      >
                        −
                      </button>
                      <span className="w-6 text-center font-semibold text-[#252B29]">{line.quantity}</span>
                      <button
                        type="button"
                        aria-label={`Add one ${line.name}`}
                        onClick={() => cart.setQuantity(line.key, line.quantity + 1)}
                        className="flex h-8 w-8 items-center justify-center rounded-full border border-[#E8EBE9] text-lg text-[#252B29]"
                      >
                        +
                      </button>
                    </span>
                  </span>
                  {priceOf(line) !== undefined && (
                    <span className="flex-none text-base font-semibold text-[#252B29]">₹{((priceOf(line) ?? 0) * line.quantity).toFixed(2)}</span>
                  )}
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

            {totals && (
              <div className="mt-5 space-y-3 rounded-2xl bg-[#F5F6F5] p-5">
                <div className="flex items-center justify-between text-sm text-[#252B29]">
                  <span>Subtotal</span>
                  <span>₹{subtotal.toFixed(2)}</span>
                </div>
                <div className="flex items-center justify-between border-t border-[#E8EBE9] pt-3">
                  <span className="text-base font-semibold text-[#252B29]">Total</span>
                  <span className="text-base font-semibold" style={{ color: primary }}>₹{totals.total}</span>
                </div>
              </div>
            )}

            <div id="checkout" className="mt-5 space-y-4 rounded-2xl bg-white p-5 shadow-sm">
              {!sessionChecked && <p className="text-sm text-[#5F6663]">Checking your session…</p>}

              {sessionChecked && !session && (
                <>
                  {!tableToken && (
                    <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">
                      Open the link on your table card to order. The link must end with the table code.
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={() => navigate(`/r/${token}/checkout${tableToken ? `?t=${encodeURIComponent(tableToken)}` : ""}`)}
                    disabled={!readyToOrder}
                    className="w-full rounded-full py-4 text-base font-semibold text-white disabled:opacity-40"
                    style={{ background: primary }}
                  >
                    Place order →
                  </button>
                </>
              )}

              {sessionChecked && session !== null && (
                <button
                  type="button"
                  onClick={placeOrder}
                  disabled={busy || !readyToOrder}
                  className="w-full rounded-full py-4 text-base font-semibold text-white disabled:opacity-40"
                  style={{ background: primary }}
                >
                  {busy ? "Sending order…" : "Place order →"}
                </button>
              )}
            </div>

            <div className="mt-6 rounded-2xl bg-[#E8F2EC] p-6 text-center">
              <p className="font-semibold text-[#252B29]">Enjoy great food!</p>
              <p className="mt-1 text-sm text-[#5F6663]">Thanks for dining with us</p>
            </div>
          </>
        )}
      </div>
    </CustomerShell>
  );
}
