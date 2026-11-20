import { useCallback, useEffect, useState } from "react";
import type { CartLinePayload } from "../services/customer";

/**
 * The cart is kept in this browser only, per restaurant QR token. It holds choices (item,
 * options, quantity), never prices. The server recalculates everything at checkout.
 */
export interface CartLine extends CartLinePayload {
  key: string;
  name: string;
  optionNames: string[];
  /** Price per portion, shown in the cart. The server still calculates the real total at checkout. */
  unitPrice?: number;
}

const storageKey = (token: string) => `rs_cart_${token}`;

/** The cart key is always rebuilt from item and options, so lines saved by older versions merge correctly. */
function keyOf(line: Pick<CartLine, "menu_item_id" | "option_ids">): string {
  return `${line.menu_item_id}|${[...line.option_ids].sort().join(",")}`;
}

function read(token: string): CartLine[] {
  try {
    const raw = localStorage.getItem(storageKey(token));
    const saved = raw ? (JSON.parse(raw) as CartLine[]) : [];
    const merged = new Map<string, CartLine>();
    for (const line of saved) {
      const key = keyOf(line);
      const existing = merged.get(key);
      if (existing) {
        existing.quantity = Math.min(20, existing.quantity + line.quantity);
      } else {
        merged.set(key, { ...line, key });
      }
    }
    return [...merged.values()];
  } catch {
    return [];
  }
}

export function useCart(token: string) {
  const [lines, setLines] = useState<CartLine[]>(() => read(token));

  useEffect(() => {
    localStorage.setItem(storageKey(token), JSON.stringify(lines));
  }, [token, lines]);

  const add = useCallback((line: Omit<CartLine, "key">) => {
    const key = keyOf(line);
    setLines((current) => {
      const existing = current.find((l) => l.key === key);
      if (existing) {
        return current.map((l) =>
          l.key === key ? { ...l, quantity: Math.min(20, l.quantity + line.quantity) } : l,
        );
      }
      return [...current, { ...line, key }];
    });
  }, []);

  const setQuantity = useCallback((key: string, quantity: number) => {
    setLines((current) =>
      quantity <= 0
        ? current.filter((l) => l.key !== key)
        : current.map((l) => (l.key === key ? { ...l, quantity: Math.min(20, quantity) } : l)),
    );
  }, []);

  // Remove the saved cart at once, so it stays empty even if this page closes straight after (for example, after placing an order).
  const clear = useCallback(() => {
    localStorage.removeItem(storageKey(token));
    setLines([]);
  }, [token]);

  const count = lines.reduce((sum, line) => sum + line.quantity, 0);
  return { lines, add, setQuantity, clear, count };
}
