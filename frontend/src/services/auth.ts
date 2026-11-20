import { api } from "./api";
import type { Me } from "../types/api";

export interface RegisterPayload {
  phone: string;
  email: string;
  password: string;
  restaurant_name: string;
  restaurant_description: string;
  owner_name: string;
  confirm_password: string;
  licence_id: string;
  pincode: string;
  city: string;
  state: string;
  country: string;
}

export const authApi = {
  async login(phone: string, password: string): Promise<{ access: string; refresh: string }> {
    const { data } = await api.post<{ access: string; refresh: string }>("/auth/login/", { phone, password });
    return data;
  },
  register: (payload: RegisterPayload) => api.post("/auth/register/start/", payload),
  resendCode: (phone: string, channel: "SMS" | "EMAIL") => api.post("/auth/register/resend/", { phone, channel }),
  verifyPhone: (phone: string, code: string, password?: string) =>
    api.post("/auth/verify-phone/", { phone, code, password: password ?? "" }),
  verifyEmail: (email: string, code: string) => api.post("/auth/verify-email/", { email, code }),
  async me(): Promise<Me> {
    const { data } = await api.get<Me>("/account/me/");
    return data;
  },
};
