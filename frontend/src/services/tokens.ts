/**
 * Token storage. Tokens are kept in localStorage for this V1 web app.
 * Note: any script injected into the page could read them, so the app must keep
 * strict content rules. Moving to httpOnly cookies is a later option.
 */
const ACCESS_KEY = "rs_access";
const REFRESH_KEY = "rs_refresh";

export const tokenStore = {
  getAccess: (): string | null => localStorage.getItem(ACCESS_KEY),
  getRefresh: (): string | null => localStorage.getItem(REFRESH_KEY),
  set(access: string, refresh?: string): void {
    localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear(): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};
