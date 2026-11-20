import { api } from "./api";

export interface KitchenStaff {
  id: string;
  name: string;
  phone: string;
  is_active: boolean;
  phone_verified: boolean;
}

export const staffApi = {
  list: async (): Promise<KitchenStaff[]> => (await api.get("/restaurant/staff/")).data,
  add: (name: string, phone: string, password: string) =>
    api.post("/restaurant/staff/", { name, phone, password, confirm_password: password }),
  setActive: (id: string, isActive: boolean) => api.post(`/restaurant/staff/${id}/status/`, { is_active: isActive }),
  resetPassword: (id: string, password: string) =>
    api.post(`/restaurant/staff/${id}/password/`, { password, confirm_password: password }),
};
