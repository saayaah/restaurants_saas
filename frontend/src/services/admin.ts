import { api } from "./api";
import type { AdminRegistrationDetail, AdminRegistrationSummary, AdminSupportItem } from "../types/api";

export const adminApi = {
  async registrations(status?: string): Promise<AdminRegistrationSummary[]> {
    const { data } = await api.get<AdminRegistrationSummary[]>("/admin/registrations/", {
      params: status ? { status } : undefined,
    });
    return data;
  },
  async registrationDetail(id: string): Promise<AdminRegistrationDetail> {
    const { data } = await api.get<AdminRegistrationDetail>(`/admin/registrations/${id}/`);
    return data;
  },
  async revealOwnerPhone(id: string, screen: "REGISTRATION_REVIEW" | "RECONSIDERATION_REVIEW"): Promise<string> {
    const { data } = await api.get<{ phone: string }>(`/admin/registrations/${id}/owner-phone/`, {
      params: { screen },
    });
    return data.phone;
  },
  changeStatus: (id: string, action: "approve" | "reject" | "suspend" | "reactivate", reason = "") =>
    api.post(`/admin/restaurants/${id}/${action}/`, { reason }),
  async supportRequests(): Promise<AdminSupportItem[]> {
    const { data } = await api.get<AdminSupportItem[]>("/admin/support-requests/", {
      params: { category: "RECONSIDERATION", status: "OPEN" },
    });
    return data;
  },
  decideReconsideration: (
    id: string,
    decision: "APPROVE" | "REJECT",
    reason: string,
    toStatus?: "PENDING_APPROVAL" | "ACTIVE",
  ) => api.post(`/admin/support-requests/${id}/decision/`, { decision, reason, to_status: toStatus ?? null }),
};
