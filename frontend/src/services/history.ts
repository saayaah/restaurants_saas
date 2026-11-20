import { api } from "./api";

export interface OrderHistory {
  date: string;
  summary: { orders: number; completed: number; rejected: number; in_progress: number; revenue: string };
  orders: {
    display_number: number;
    table_number: string | null;
    status: string;
    total: string;
    time: string;
    items: { name: string; quantity: number }[];
  }[];
}

export const historyApi = {
  day: async (date: string): Promise<OrderHistory> => (await api.get(`/restaurant/orders/history/?date=${date}`)).data,
};
