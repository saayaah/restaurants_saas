import { api } from "./api";

/** Password recovery by email code. The forgot step always gives the same answer, so it never reveals an account. */
export const passwordResetApi = {
  forgot: (email: string) => api.post("/auth/password/forgot/", { email }),
  reset: (email: string, code: string, newPassword: string) =>
    api.post("/auth/password/reset/", { email, code, new_password: newPassword }),
};
