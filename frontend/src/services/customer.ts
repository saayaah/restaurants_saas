import { api } from "./api";
import type { CartValidation, PublicMenu, SessionOrder, SessionView } from "../types/api";

export interface CartLinePayload {
  menu_item_id: string;
  quantity: number;
  option_ids: string[];
}

/**
 * Customer calls. There are no accounts. A guest proves their phone once per dining session,
 * and the server then holds the session in an HttpOnly cookie. The browser never reads that
 * cookie, and nothing sensitive is kept in localStorage.
 */
export const customerApi = {
  async menu(token: string): Promise<PublicMenu> {
    return (await api.get<PublicMenu>(`/public/r/${token}/menu/`)).data;
  },
  async validateCart(token: string, mode: string, items: CartLinePayload[]): Promise<CartValidation> {
    return (await api.post<CartValidation>(`/public/r/${token}/cart/validate/`, { mode, items })).data;
  },
  async session(token: string): Promise<SessionView> {
    return (await api.get<SessionView>(`/public/r/${token}/session/`)).data;
  },
  async tableEntry(tableToken: string): Promise<{ table_number: string; menu_token: string; table_token: string }> {
    return (await api.get(`/public/t/${tableToken}/`)).data;
  },
  async startCheck(token: string, body: { phone: string; mode: string; table_number?: string; table_token?: string }): Promise<{ check_id: string }> {
    return (await api.post(`/public/r/${token}/session/checks/`, body)).data;
  },
  resendCode: (token: string, checkId: string) => api.post(`/public/r/${token}/session/checks/${checkId}/resend/`),
  async confirmCode(token: string, checkId: string, code: string): Promise<SessionView> {
    return (await api.post<SessionView>(`/public/r/${token}/session/checks/${checkId}/confirm/`, { code })).data;
  },
  async requestBill(token: string): Promise<SessionView> {
    return (await api.post<SessionView>(`/public/r/${token}/session/bill-request/`, {})).data;
  },
  async placeOrder(
    token: string,
    body: { mode: string; items: CartLinePayload[]; idempotency_key: string },
  ): Promise<SessionOrder & { created: boolean }> {
    return (await api.post(`/public/r/${token}/session/orders/`, body)).data;
  },
};
