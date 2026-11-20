import { api } from "./api";

export interface StatementPayment {
  reference: string;
  status: "SUBMITTED" | "VERIFIED" | "REJECTED";
  submitted_at: string;
  note: string;
}

export interface Statement {
  id: string;
  period_start: string;
  period_end: string;
  order_count: number;
  amount: string;
  due_at: string;
  status: "OPEN" | "PAID";
  overdue: boolean;
  upi_qr_data: string | null;
  payments: StatementPayment[];
}

export interface CommissionStats {
  total_orders: number;
  completed_orders: number;
  rejected_orders: number;
  in_progress_orders: number;
  eligible_commission_orders: number;
  commission_generated: string;
  commission_paid: string;
  outstanding: string;
}

export interface SettlementRow {
  id: string;
  restaurant_name: string;
  reference: string;
  amount: string;
  period: string;
  status: string;
  submitted_at: string;
}

export const ownerCommissionApi = {
  async summary(): Promise<{ stats: CommissionStats; statements: Statement[] }> {
    return (await api.get("/restaurant/commissions/summary/")).data;
  },
  submitReference: (statementId: string, reference: string) =>
    api.post(`/restaurant/statements/${statementId}/payment/`, { reference }),
};

export const adminCommissionApi = {
  async platform(): Promise<{ restaurants: (CommissionStats & { restaurant_id: string; name: string; status: string })[] }> {
    return (await api.get("/admin/platform/stats/")).data;
  },
  async pending(): Promise<SettlementRow[]> {
    return (await api.get("/admin/settlements/")).data;
  },
  generate: () => api.post("/admin/statements/generate/", {}),
  verify: (id: string, note = "") => api.post(`/admin/settlements/${id}/verify/`, { note }),
  reject: (id: string, note: string) => api.post(`/admin/settlements/${id}/reject/`, { note }),
  restrict: (restaurantId: string, reason: string) => api.post(`/admin/restaurants/${restaurantId}/restrict/`, { reason }),
  reactivate: (restaurantId: string, reason: string) => api.post(`/admin/restaurants/${restaurantId}/reactivate/`, { reason }),
};
