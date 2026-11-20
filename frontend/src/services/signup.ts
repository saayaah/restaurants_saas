import { api } from "./api";

/** Sign-up steps that run before the details are submitted. */
export const signupApi = {
  config: async (): Promise<{ phone_verification_required: boolean }> => (await api.get("/public/config/")).data,
  emailCode: (email: string, phone: string) => api.post("/auth/signup/email-code/", { email, phone }),
  phoneCode: (phone: string) => api.post("/auth/signup/phone-code/", { phone }),
};
