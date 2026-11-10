import axios, { type InternalAxiosRequestConfig } from "axios";
import { tokenStore } from "./tokens";

/**
 * Centralized API client. Adds the access token to each request and refreshes it
 * once when the server reports it has expired. Business rules live in the backend.
 */
export const api = axios.create({
  baseURL: "/api/v1",
  timeout: 15000,
  headers: { Accept: "application/json" },
});

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

api.interceptors.request.use((config) => {
  const token = tokenStore.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refresh = tokenStore.getRefresh();
  if (!refresh) return null;
  try {
    const { data } = await axios.post<{ access: string }>("/api/v1/auth/refresh/", { refresh });
    tokenStore.set(data.access);
    return data.access;
  } catch {
    tokenStore.clear();
    return null;
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config as RetryableConfig | undefined;
    if (error.response?.status === 401 && original && !original._retry && tokenStore.getRefresh()) {
      original._retry = true;
      refreshing = refreshing ?? refreshAccessToken().finally(() => {
        refreshing = null;
      });
      const token = await refreshing;
      if (token) {
        original.headers.Authorization = `Bearer ${token}`;
        return api(original);
      }
    }
    return Promise.reject(error);
  },
);
