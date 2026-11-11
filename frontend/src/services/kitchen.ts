import { api } from "./api";

export type KitchenStatus = "RECEIVED" | "PREPARING" | "READY" | "COMPLETED" | "REJECTED";

export interface KitchenOrder {
  order_id: string;
  display_number: number;
  table_number: string | null;
  status: KitchenStatus;
  created_at: string;
  items: { name: string; quantity: number; notes: string; options: string[] }[];
}

/** Kitchen and owner order calls. The server decides what each role may do. */
export const kitchenApi = {
  async orders(): Promise<KitchenOrder[]> {
    return (await api.get<KitchenOrder[]>("/kitchen/orders/")).data;
  },
  setStatus: (orderId: string, toStatus: KitchenStatus, reason = "") =>
    api.post<KitchenOrder>(`/kitchen/orders/${orderId}/status/`, { to_status: toStatus, reason }),
};
