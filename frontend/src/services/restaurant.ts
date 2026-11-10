import { api } from "./api";
import type { RegistrationStatus, StaffMember, SupportRequestItem } from "../types/api";

export const restaurantApi = {
  async registrationStatus(): Promise<RegistrationStatus> {
    const { data } = await api.get<RegistrationStatus>("/restaurant/registration-status/");
    return data;
  },
  async staff(): Promise<StaffMember[]> {
    const { data } = await api.get<StaffMember[]>("/restaurant/staff/");
    return data;
  },
  addStaff: (phone: string) => api.post("/restaurant/staff/", { phone }),
  async supportRequests(): Promise<SupportRequestItem[]> {
    const { data } = await api.get<SupportRequestItem[]>("/support-requests/");
    return data;
  },
  requestReconsideration: (subject: string, body: string) =>
    api.post("/support-requests/", { category: "RECONSIDERATION", subject, body }),
};
