import { useEffect, useRef, useState } from "react";
import { useAuth } from "../../app/AuthContext";
import { useKitchenFeed } from "../../app/useKitchenFeed";
import { kitchenApi, type KitchenOrder, type KitchenStatus } from "../../services/kitchen";
import { errorMessage } from "../../services/errors";
import { ErrorBanner } from "../../components/Form";

const COLUMNS: { status: KitchenStatus; title: string }[] = [
  { status: "RECEIVED", title: "New" },
  { status: "PREPARING", title: "Preparing" },
  { status: "READY", title: "Ready" },
];

/** A short two-tone alert, made in the browser (no sound file needed). */
function playAlert(context: AudioContext) {
  const tone = (start: number, frequency: number) => {
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    oscillator.frequency.value = frequency;
    gain.gain.value = 0.25;
    oscillator.connect(gain);
    gain.connect(context.destination);
    oscillator.start(context.currentTime + start);
    oscillator.stop(context.currentTime + start + 0.25);
  };
  tone(0, 880);
  tone(0.35, 1175);
}

export default function KitchenPage() {
  const { me } = useAuth();
  const isOwner = me?.memberships.some((m) => m.role === "OWNER") ?? false;
  const { orders, link, setOrders } = useKitchenFeed();
  const [error, setError] = useState<string | null>(null);
  const [flash, setFlash] = useState<string | null>(null);
  const [soundOn, setSoundOn] = useState(true);
  const soundRef = useRef(true);
  const audioRef = useRef<AudioContext | null>(null);
  const seen = useRef<Set<string> | null>(null);
  const mountedAt = useRef(Date.now());

  useEffect(() => {
    soundRef.current = soundOn;
  }, [soundOn]);

  // A new order that arrives after the screen opens triggers the alert. Orders already waiting do not.
  useEffect(() => {
    const received = orders.filter((o) => o.status === "RECEIVED");
    if (seen.current === null || Date.now() - mountedAt.current < 3000) {
      seen.current = new Set(received.map((o) => o.order_id));
      return;
    }
    const fresh = received.filter((o) => !seen.current?.has(o.order_id));
    if (fresh.length === 0) return;
    fresh.forEach((o) => seen.current?.add(o.order_id));
    const latest = fresh[fresh.length - 1];
    setFlash(`New order #${latest.display_number}${latest.table_number ? ` · Table ${latest.table_number}` : ""}`);
    window.setTimeout(() => setFlash(null), 10000);
    if (soundRef.current) {
      try {
        if (!audioRef.current) audioRef.current = new AudioContext();
        if (audioRef.current.state === "suspended") audioRef.current.resume();
        playAlert(audioRef.current);
      } catch {
        // The browser does not allow sound here. The on-screen alert still shows.
      }
    }
    if (navigator.vibrate) navigator.vibrate([250, 120, 250]);
  }, [orders]);

  async function move(order: KitchenOrder, to: KitchenStatus) {
    setError(null);
    try {
      await kitchenApi.setStatus(order.order_id, to);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function reject(order: KitchenOrder) {
    const reason = window.prompt("Why is this order being rejected? (the guest will not be charged)");
    if (!reason || !reason.trim()) return;
    setError(null);
    try {
      await kitchenApi.setStatus(order.order_id, "REJECTED", reason.trim());
      setOrders((current) => current.filter((o) => o.order_id !== order.order_id));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const newCount = orders.filter((o) => o.status === "RECEIVED").length;

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <span className="text-base text-slate-300">
          {link === "live" ? "Live" : link === "connecting" ? "Connecting…" : "Offline: refreshing every 15 seconds"}
          {newCount > 0 && <span className="ml-3 font-semibold text-amber-300">{newCount} waiting</span>}
        </span>
        <button
          type="button"
          className="min-h-12 rounded-md border border-slate-500 px-4 py-2 text-base"
          onClick={() => {
            setSoundOn((on) => !on);
            if (!audioRef.current) audioRef.current = new AudioContext();
          }}
        >
          Sound: {soundOn ? "on" : "off"}
        </button>
      </div>

      {flash && (
        <div className="mb-4 animate-pulse rounded-lg bg-amber-400 p-4 text-center text-2xl font-bold text-slate-900" role="alert">
          {flash}
        </div>
      )}
      <ErrorBanner message={error} />

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {COLUMNS.map((column) => (
          <section key={column.status} className="rounded-lg bg-slate-800 p-3">
            <h2 className="mb-3 text-base font-semibold uppercase tracking-wide text-slate-300">
              {column.title} ({orders.filter((o) => o.status === column.status).length})
            </h2>
            <div className="space-y-3">
              {orders.filter((o) => o.status === column.status).map((order) => (
                <article key={order.order_id} className="rounded-md bg-white p-4 text-slate-900">
                  <div className="flex justify-between text-2xl font-bold">
                    <span>#{order.display_number}</span>
                    <span>{order.table_number ? `Table ${order.table_number}` : "Counter"}</span>
                  </div>
                  <ul className="mt-3 space-y-2 text-lg">
                    {order.items.map((item, index) => (
                      <li key={index}>
                        {item.quantity} × {item.name}
                        {item.options.length > 0 && <span className="text-slate-600"> ({item.options.join(", ")})</span>}
                        {item.notes && <div className="text-base text-red-700">Note: {item.notes}</div>}
                      </li>
                    ))}
                  </ul>
                  <div className="mt-4 flex flex-col gap-2">
                    {column.status === "RECEIVED" && (
                      <button type="button" className="min-h-14 rounded-md bg-slate-900 px-4 py-3 text-lg font-semibold text-white" onClick={() => move(order, "PREPARING")}>
                        Start preparing
                      </button>
                    )}
                    {column.status === "RECEIVED" && isOwner && (
                      <button type="button" className="min-h-12 rounded-md border border-red-300 px-4 py-2 text-base text-red-700" onClick={() => reject(order)}>
                        Reject
                      </button>
                    )}
                    {column.status === "PREPARING" && (
                      <button type="button" className="min-h-14 rounded-md bg-slate-900 px-4 py-3 text-lg font-semibold text-white" onClick={() => move(order, "READY")}>
                        Finished preparing
                      </button>
                    )}
                    {column.status === "READY" && isOwner && (
                      <button type="button" className="min-h-14 rounded-md bg-green-700 px-4 py-3 text-lg font-semibold text-white" onClick={() => move(order, "COMPLETED")}>
                        Completed
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
