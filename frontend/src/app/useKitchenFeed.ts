import { useEffect, useState } from "react";
import { kitchenApi, type KitchenOrder } from "../services/kitchen";
import { tokenStore } from "../services/tokens";

type Link = "connecting" | "live" | "offline";

/**
 * Live kitchen queue. Opens a WebSocket and authenticates with the first message, so the token
 * never appears in the address. If the socket is unavailable, the list refreshes every 15 seconds.
 */
export function useKitchenFeed() {
  const [orders, setOrders] = useState<KitchenOrder[]>([]);
  const [link, setLink] = useState<Link>("connecting");

  useEffect(() => {
    let socket: WebSocket | null = null;
    let closed = false;

    const refresh = () => kitchenApi.orders().then((list) => !closed && setOrders(list)).catch(() => undefined);
    refresh();
    const poll = window.setInterval(refresh, 15000);

    const scheme = window.location.protocol === "https:" ? "wss" : "ws";
    socket = new WebSocket(`${scheme}://${window.location.host}/ws/kitchen/`);
    socket.onopen = () => socket?.send(JSON.stringify({ type: "auth", token: tokenStore.getAccess() }));
    socket.onmessage = (message) => {
      const data = JSON.parse(message.data);
      if (data.type === "ready") {
        setLink("live");
        return;
      }
      if (data.type === "order.status_changed") {
        const order = data.order as KitchenOrder;
        setOrders((current) => {
          const others = current.filter((o) => o.order_id !== order.order_id);
          // Finished orders leave the queue.
          return order.status === "COMPLETED" || order.status === "REJECTED" ? others : [...others, order].sort(
            (a, b) => a.created_at.localeCompare(b.created_at),
          );
        });
      }
    };
    socket.onclose = () => !closed && setLink("offline");
    socket.onerror = () => !closed && setLink("offline");

    return () => {
      closed = true;
      window.clearInterval(poll);
      socket?.close();
    };
  }, []);

  return { orders, link, setOrders };
}
