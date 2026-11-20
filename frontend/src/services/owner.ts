import { api } from "./api";
import type {
  BillView,
  OwnerSessionSummary,
  SessionOrder,
  MenuCategory,
  MenuItemRecord,
  ModifierGroupItem,
  ModifierOptionItem,
  QRInfo,
  RestaurantProfile,
  RestaurantSettings,
  TableRecord,
} from "../types/api";

/** Owner-only calls for restaurant setup (Phase 3). The backend scopes everything to the owner's restaurant. */
export const ownerApi = {
  async profile(): Promise<RestaurantProfile> {
    return (await api.get<RestaurantProfile>("/restaurant/profile/")).data;
  },
  async updateProfile(body: { name?: string; description?: string }): Promise<RestaurantProfile> {
    return (await api.patch<RestaurantProfile>("/restaurant/profile/", body)).data;
  },
  async settings(): Promise<RestaurantSettings> {
    return (await api.get<RestaurantSettings>("/restaurant/settings/")).data;
  },
  async updateSettings(body: Partial<RestaurantSettings>): Promise<RestaurantSettings> {
    return (await api.patch<RestaurantSettings>("/restaurant/settings/", body)).data;
  },

  async categories(): Promise<MenuCategory[]> {
    return (await api.get<MenuCategory[]>("/restaurant/categories/")).data;
  },
  async createCategory(name: string, sortOrder: number): Promise<MenuCategory> {
    return (await api.post<MenuCategory>("/restaurant/categories/", { name, sort_order: sortOrder })).data;
  },
  async updateCategory(id: string, body: Partial<Pick<MenuCategory, "name" | "sort_order" | "is_active">>) {
    return (await api.patch<MenuCategory>(`/restaurant/categories/${id}/`, body)).data;
  },

  async items(): Promise<MenuItemRecord[]> {
    return (await api.get<MenuItemRecord[]>("/restaurant/items/")).data;
  },
  async createItem(body: {
    category_id: string;
    name: string;
    description: string;
    price_rupees: string;
    is_available: boolean;
  }): Promise<MenuItemRecord> {
    return (await api.post<MenuItemRecord>("/restaurant/items/", body)).data;
  },
  async updateItem(id: string, body: Partial<{ name: string; description: string; price_rupees: string; is_available: boolean; is_active: boolean }>) {
    return (await api.patch<MenuItemRecord>(`/restaurant/items/${id}/`, body)).data;
  },

  async createModifierGroup(itemId: string, body: { name: string; min_select: number; max_select: number; is_required: boolean }) {
    return (await api.post<ModifierGroupItem>(`/restaurant/items/${itemId}/modifier-groups/`, body)).data;
  },
  async updateModifierGroup(id: string, body: Partial<{ name: string; is_active: boolean }>) {
    return (await api.patch<ModifierGroupItem>(`/restaurant/modifier-groups/${id}/`, body)).data;
  },
  async createModifierOption(groupId: string, body: { name: string; extra_price_rupees: string }) {
    return (await api.post<ModifierOptionItem>(`/restaurant/modifier-groups/${groupId}/options/`, body)).data;
  },
  async updateModifierOption(id: string, body: Partial<{ name: string; is_available: boolean; is_active: boolean }>) {
    return (await api.patch<ModifierOptionItem>(`/restaurant/modifier-options/${id}/`, body)).data;
  },

  async tables(): Promise<TableRecord[]> {
    return (await api.get<TableRecord[]>("/restaurant/tables/")).data;
  },
  async createTable(number: string): Promise<TableRecord> {
    return (await api.post<TableRecord>("/restaurant/tables/", { number })).data;
  },
  async updateTable(id: string, body: Partial<{ number: string; is_active: boolean }>): Promise<TableRecord> {
    return (await api.patch<TableRecord>(`/restaurant/tables/${id}/`, body)).data;
  },

  async markTableCleaned(id: string): Promise<TableRecord> {
    return (await api.post<TableRecord>(`/restaurant/tables/${id}/mark-cleaned/`, {})).data;
  },
  async sessions(status = "ACTIVE"): Promise<OwnerSessionSummary[]> {
    return (await api.get<OwnerSessionSummary[]>("/restaurant/sessions/", { params: { status } })).data;
  },
  async sessionDetail(id: string): Promise<OwnerSessionSummary & { orders: SessionOrder[]; bill: BillView | null }> {
    return (await api.get(`/restaurant/sessions/${id}/`)).data;
  },

  async qr(): Promise<QRInfo> {
    return (await api.get<QRInfo>("/restaurant/qr/")).data;
  },
  async regenerateQr(): Promise<QRInfo> {
    return (await api.post<QRInfo>("/restaurant/qr/regenerate/", {})).data;
  },
};

/** Billing calls (Phase 6). Owner only; the server enforces it. */
export const billingApi = {
  async billRequests(): Promise<{ id: string; table_number: string | null; status: string }[]> {
    return (await api.get("/restaurant/bill-requests/")).data;
  },
  advanceBillRequest: (id: string, toStatus: "PROCESSING" | "COMPLETED") =>
    api.post(`/restaurant/bill-requests/${id}/status/`, { to_status: toStatus }),
  issueBill: (sessionId: string) => api.post(`/restaurant/sessions/${sessionId}/bill/`, {}),
  recordPayment: (billId: string, amount: string, method: string) =>
    api.post(`/restaurant/bills/${billId}/payments/`, { amount, method }),
  voidBill: (billId: string, reason: string) => api.post(`/restaurant/bills/${billId}/void/`, { reason }),
  closeSession: (sessionId: string) => api.post(`/restaurant/sessions/${sessionId}/close/`, {}),
};

/** Table codes (one per table) for the printed cards. */
export const tableCodeApi = {
  async createCode(tableId: string, regenerate = false): Promise<TableRecord> {
    return (await api.post<TableRecord>(`/restaurant/tables/${tableId}/qr/`, { regenerate })).data;
  },
};
