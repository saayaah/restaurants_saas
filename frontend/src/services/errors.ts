import axios from "axios";

/** Turns any failed request into a short message that is safe to show a user. */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const body = error.response?.data as { error?: { message?: string } } | undefined;
    if (body?.error?.message) return body.error.message;
    if (error.response?.status === 401) return "Your session has ended. Please sign in again.";
    if (error.response?.status === 403) return "You do not have permission to do that.";
    if (error.response?.status === 404) return "That item could not be found.";
    if (!error.response) return "The server could not be reached. Check your connection and try again.";
  }
  return "Something went wrong. Please try again.";
}

/** Field-level messages from DRF validation errors, e.g. { phone: ["..."] }. */
export function fieldErrors(error: unknown): Record<string, string> {
  if (!axios.isAxiosError(error)) return {};
  const data = error.response?.data as Record<string, unknown> | undefined;
  if (!data || typeof data !== "object") return {};
  const result: Record<string, string> = {};
  for (const [key, value] of Object.entries(data)) {
    if (key === "error") continue;
    if (Array.isArray(value) && typeof value[0] === "string") result[key] = value[0];
  }
  return result;
}

/** The machine-readable error code from the backend, e.g. SESSION_EXPIRED. */
export function errorCodeOf(error: unknown): string | undefined {
  if (!axios.isAxiosError(error)) return undefined;
  return (error.response?.data as { error?: { code?: string } } | undefined)?.error?.code;
}
